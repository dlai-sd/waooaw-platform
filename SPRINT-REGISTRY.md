# WAOOAW Platform — Sprint Registry

**Last Updated:** 2027-01-01 · **Version:** 1.45.0 · **Work Contracts:** 227 Work Contracts recorded · 168 with merged-PR evidence · 59 without

**Reference hierarchy:** This file is the canonical compact Work Contract and delivery index. `README.md`
is the operator entry and routing summary; `constitution/PROJECT_STATE.md` records only the current
institutional checkpoint. Work Contract files remain authoritative for scope and acceptance, while
merged PR metadata is authoritative for whether an implementation or plan actually reached `main`.

Identifier inventory excludes never-created WC-004, WC-035, and reserved WC-044 through WC-048.
WC-076 has two records: the active GOAL-006 Phase 3 execution contract and the accepted PR #292
constitutional-repair record. Agents must select the record by title and Goal, not identifier alone.

---

## Active & Planned Sprints

| WC | Title | Track | Status | Depends On | Key Outcome |
|---|---|---|---|---|---|
| **WC-034** | Hybrid Web Application Shell | Next.js 14 PWA | F0–F6 COMPLETE · F7 ROUTED TO WC-064→WC-069 · PROPORTIONAL F8 COMPLETE | WC-057→WC-069 · ADR-017 · IB-014 · FA-031 · FA-034 · FA-041 · FA-043 | Released F1–F6 slices passed independent review and merged; Founder commercial governance now follows the separately gated WC-064 program |
| **WC-064** | Founder Commercial Governance Program Design | Federated design and grooming | DESIGN COMPLETE · PR #277 MERGED as `e9a1150` · IMPLEMENTATION UNAUTHORIZED | WC-027 · WC-031 · WC-042 · WC-043 · WC-049 · WC-063 supersession · R-099 · ACK-12 | Eight owner contributions, integrated design, and WC-065 grooming approved; implementation remains separately gated |
| **WC-065** | Founder Offerability And Commercial Composition | Iteration 1 | IMPLEMENTATION-READY SPECIFICATION — AUTHORIZATION GATED | WC-064 exact reviewed design | Defensible offering composition, expected economics, policy-bounded calculated risk, and publication/hiring decision; protected policy values and implementation authority remain pending |
| **WC-066** | Customer And Employed-Agent Oversight | Iteration 2 | PLANNED CANDIDATE — IMPLEMENTATION UNAUTHORIZED | WC-065 evidence | Outcome, resource, participation, quality, economics, and governed correction review |
| **WC-067** | Operational Exceptions And Reconciliation | Iteration 3 | PLANNED CANDIDATE — IMPLEMENTATION UNAUTHORIZED | WC-065 · WC-066 · WBE reconciliation | Provider, cost, attribution, provisional, settled, refund, credit, and operational exception governance |
| **WC-068** | Portfolio Economics And Institutional Learning | Iteration 4 | PLANNED CANDIDATE — IMPLEMENTATION UNAUTHORIZED | Settled WC-065→WC-067 cohort evidence | Portfolio economics, resilience, commercial policy, offering, provider, and governed learning proposals |
| **WC-069** | Helpdesk And Support Administration | Iteration 5 | DEFERRED — GROOMING/IMPLEMENTATION UNAUTHORIZED | Real customer-case evidence · WC-065→WC-068 | Support administration only if evidence proves a separate capability is necessary |
| **WC-076** | GOAL-006 Phase 3 Execution | Cloud delivery and environment promotion | IN PROGRESS · P3-EX01→10 PASSED · P3-EX11 OFFLINE READINESS PENDING · PRODUCTION PROHIBITED | WC-071→074 · FA-052 · PR #371 · PR #388 | Demo accepted and UAT verified from one exact-six release; recent readiness repairs are merged, while dark-Production handover and owner inputs remain open |
| **WC-090** | Facebook Login Enablement And Google Readiness Repair | Demo identity delivery | IMPLEMENTATION AND FOLLOW-UP REPAIRS MERGED · REAL PROVIDER/DEMO ACCEPTANCE REMAINS BOUNDED | WC-084 SP-04 and §6.4 · PR #416 · Meta/Google protected credentials | PRs #417→#421, #426, #428→#430 and #433→#436 merged provider-neutral broker delivery, deployment/readiness repairs, progressive auth completion and CSP-safe Keycloak logout; real Google/Facebook account acceptance is not inferred |
| **WC-091** | Environment Readiness And Data Continuity | Three-iteration delivery; I1 disposable Demo readiness | I1 MERGED · I2 UAT AND I3 DARK PRODUCTION REMAIN SEPARATELY GATED | WC-076 · WC-077 · WC-085 · WC-086 · WC-090 | PRs #422→#424 merged the I1 plan, disposable Demo implementation and HMAC deployment repair; local/emulator and merged source evidence do not prove real-account acceptance or authorize I2/I3 |
| **WC-099** | Demo Customer Journey And Application Shell Remediation | Customer journey repair | IMPLEMENTATION MERGED · ACTUAL-CLOUD INTEGRATED JOURNEY REMAINS GATED | WC-092→098 · PRs #452/#454 | Local evidence covers fresh account selection and journey repairs; exact-release Demo acceptance remains separate |
| **WC-100** | Engineering Validation Efficiency | Validation control improvement | IMPLEMENTATION MERGED · SHADOW ACTIVATION EVIDENCE REMAINS GATED | WC-099 · PR #449 | Change-aware validation and immutable evidence controls merged without replacing authoritative CI |
| **WC-102** | Docker-Only Validation Control Plane | Validation control implementation | IMPLEMENTATION MERGED · SELECTIVE ENFORCEMENT REMAINS GATED | WC-100 · WC-101 · ADR-050 · PR #456 | Docker-only control plane merged; 20-sample Shadow floor and Founder activation remain required |
| **WC-103** | Multi-Tenant Authentication Journeys | Customer identity and session integrity | IMPLEMENTATION MERGED · REAL PROVIDER ACCEPTANCE DEFERRED | WC-083 · WC-090 · WC-092→099 · PRs #459/#465/#469 | Provider-neutral authentication, registration, logout, account switching, stale-session controls and catalog-managed Demo secrets are merged; real Google/Facebook acceptance remains separate |
| **WC-104** | End-to-End Docker Runner Supply And Cache Reuse | Validation infrastructure | IMPLEMENTATION AND FOLLOW-UP REPAIRS MERGED · SELECTIVE ENFORCEMENT GATED | WC-100→102 · ADR-050 · PRs #461/#462/#464/#466/#467 | Immutable Docker runner supply, deterministic evidence reuse and bounded validation repair are merged; selective enforcement remains Founder-gated |
| **WC-110** | Product Validation Qualification Repair | Product validation repair | PARTIAL IMPLEMENTATION MERGED · CUSTOMER SCENARIOS PARKED · FINAL QUALIFICATION OPEN | WC-109 Stage 4 · CB-011 | PR #482 restored product-owned validation scope; WC110-R005→R007 remain explicitly parked, and the complete same-candidate qualification remains open |
| **WC-112** | Customer Access And Agent Acquisition Integrity | Login/Register/Logout and Trial/Hire customer journeys | DRAFT EVOLVING · IMPLEMENTATION CANDIDATE · AUTHOR REVIEW COMPLETE · MANDATORY DOCKER GATE PASS · PR READY · DOWNSTREAM EXCEPTION POLICY BLOCKED | WC-083→WC-110 · live Demo read-only evidence · OAuth/OIDC/OWASP/Razorpay guidance | Commit `cd134985` implements identity-bound Acquisition Intent, exact Employment Contract acceptance, exact Agent + Version Trial/coupon policy, concurrency-safe coupon reservation, resilient commercial handoff and mode-specific checkout; all seven impact-selected precheck gates pass, while logout completion, lifecycle precedence, paid-customer remedy and incident/refund policy remain blocked |
| **WC-113** | Conversational Employment Workspace And Agent Conformance | Enterprise Architecture and downstream handoff | EA PACKAGE PASS · FOUNDER REVIEW PENDING · IMPLEMENTATION AND PROTOCOL ACTIVATION UNAUTHORIZED | Founder requirements · AEEC · Conversation Core · Relationship Workspace · ADR-035 · C-034/C-039/C-094 | Defines the universal three-phase conversational employment interface, visual workboard, readiness gates, all-agent conformance migration, DMA proof and downstream office plan |
| **WC-114** | Conversational Employment Solution Contract | Solution Architecture and specialist closure | FOUNDER-ACCEPTED CANDIDATE 2 · IMPLEMENTATION AUTHORIZED UNDER WC-115 · PROTOCOL ACTIVATION UNAUTHORIZED | WC-113 §11.1 · ADR-051 · Conversation Core · Relationship Workspace | Closes Data/Security/AI/Product profiles and repairs calendar, authentication, command/replay, AIR, Stop-fitness and mixed-major candidate contracts |
| **WC-115** | Conversational Employment Protocol Implementation | Platform IT Expert implementation handoff | FOUNDER-AUTHORIZED FOR IMPLEMENTATION · PROTOCOL ACTIVATION AND DEPLOYMENT UNAUTHORIZED | WC-114 candidate.2 · ADR-051 · five candidate OpenAPI contracts · specialist profile | Atomizes the existing-deployable implementation, generated-client ownership, state, reconciliation, privacy-safe failures, Docker-only evidence, rollback and hard stops |
| **WC-119** | Authentication Session Account-Switch Recovery | Bounded identity defect repair | IMPLEMENTATION CANDIDATE QUALIFIED · FOUNDER REVIEW PENDING · DEPLOYMENT UNAUTHORIZED | Identity Boundary §11 · AUTH-STATE-01 · WC105-R028/R043/R044 · Azure Demo evidence | Clears stale WAOOAW and Keycloak authority through nonce-bound RP logout before a different broker actor can authenticate; preserves fail-closed mismatch protection |

### Parked Owner Contracts From Delivered WC-084

WC-084's authenticated portal implementation is merged. Its Section 9.2 `AMEND`/`CREATE` entries are
parked dependencies for later slices, not completed capabilities and not reasons to reopen WC-084:

| Capability | Pending owner-contract work | Accountable owners |
|---|---|---|
| Identity session, profile and settings | Sign-out closure, protected-draft cleanup, login-method management, customer/organization profile, locale/theme persistence, security actions, assurance and account switching | INST-005 with Identity, Product, BP, Data and Security owners |
| Billing | Confirm portal allowance forecast, payment state, assumptions, consequences, freshness and unavailable semantics from WBE/BP truth; no browser calculation | INST-005 with WBE and BP owners |
| Alerts and data | Define the cross-relationship ordered feed, cursor, read/acknowledge behavior, action destination, provenance, retention and correction | INST-005 with Product, BP, INST-006 and INST-007 |
| Marketplace and later customer outcomes | Bind browse/filter and trial/hire semantics; define induction, goals, outcomes and Operations eligibility without browser-owned state | INST-005 with Product, BP, Professional, Data and Security owners |

### Superseded Work Contracts

| WC | Historical title | Status | Successor |
|---|---|---|---|
| **WC-063** | WC-034 F7 Founder Administration | SUPERSEDED BEFORE IMPLEMENTATION | WC-064 program design and WC-065→WC-069 iterations |

**Reserved customer-first roadmap:** WC-044→WC-048. These identifiers describe Founder-approved sequencing in the 2026-08-07 strategy record; Work Contracts have not yet been created.

---

## Recent PR Reconciliation — 2026-08-23 Through 2026-10-06

| Work Contract | Merged PRs in period | Reconciled delivery state |
|---|---|---|
| WC-058 | #433 | Progressive login and registration completion merged as a follow-up against the established S01→S06 journey contract |
| WC-071 | #367→#369 | Post-intake deployment automation, scoped RBAC preflight, and Web OpenSSL/scan repair; PR metadata cites WC-071, but these do not change its intake-and-planning completion boundary |
| WC-076 | #339→#366, #370→#372, #389→#391, #393→#398 | GOAL-006 Demo/UAT delivery, workflow consolidation follow-up, dependency recovery, runtime readiness, and verification repairs; PR #371 (`7211eb8`) remains the accepted Demo/UAT baseline, P3-EX11 handover remains pending, and Production remains unauthorized |
| WC-077 | #373 (`9b3163d`) | Shared Identity Foundation implementation merged; provider activation and cloud execution remain separately gated |
| WC-078 | #374→#376, #399→#403 (`0b82611`) | Public Acquisition Experience plan, architecture repair, implementation, visual requirements, agent spotlight, and public-shell polish merged, including public routes, configurable content/theme, localization/RTL, SEO, consent-governed acquisition, and qualification assets |
| WC-079 | #377→#379, #381 (`4e2f73e`) | Agent Admission Contract plan repairs, AEEC foundation acceptance, and implementation merged |
| WC-080 | #382→#384, #386 (`86c5714`) | Agent Runtime Adapter plan, owner-contract repairs, and implementation merged |
| WC-081 | #388 (`72123e5`) | Lightweight cloud workflow consolidation merged; exact-six promotion remains preserved and Production activation remains out of scope |
| WC-082 | #392 (`15bef3f`) | IB-031 QA Promotion and Continuous Quality Maturity backlog grooming merged; implementation remains unauthorized |
| WC-083 | #404 (`99d42da`) | Route-backed authentication dialog merged with return-to preservation, accessible dialog behavior, and fail-closed authentication entry points |
| WC-084 | #405→#407 (`3496d11`), #435 (`9c500a6`) | Auth readiness plan, customer-portal handoff, and implementation merged; PR #435 restored the progressive customer portal workspace and responsive acceptance behavior |
| WC-085 | #408→#409 (`44afa9f`) | WC-084 remediation and evidence closure merged, repairing qualification, integration, and CI-readiness gaps |
| WC-086 | #410 (`7c52238`) | Demo RBAC propagation retry merged, making bounded role-assignment propagation reliable without weakening authorization checks |
| WC-087 | #411→#412 (`0883d21`) | Immutable agent-instance and multi-agent foundation merged with exact admission/version binding, same-type instance isolation, and Demo identity-reader secret seeding |
| WC-088 | #413 (`9228c09`) | Customer Multi-Agent and Skill Journey merged with canonical My Experts, relationship switching, governed skill decisions, and cross-agent isolation proof |
| WC-088 | #414 (`c6c0ca5`) | Demo Google manifest activation intent merged without claiming real-user acceptance; subsequent readiness repair is tracked by WC-090 |
| WC-089 | #415 (`423136a`), #438→#439 (`b546ca0`) | Owner-reviewed plan followed by the DMA Release 1 thin vertical slice and exact-seven release/deployment code; provider access, cloud mutation, deployment execution and customer acceptance remain prohibited or separately gated |
| WC-090 | #417→#421, #426, #428→#430, #433→#436 (`5430aff`) | Demo broker delivery and bounded follow-ups merged through progressive login/registration, deployment/readiness repairs and CSP-safe Keycloak logout; closed PR #427 is excluded, and real provider/Demo acceptance remains separately evidenced |
| WC-091 | #422→#424 (`7c11f9f`), #426, #430 | I1 disposable Demo readiness plan, implementation and HMAC deployment repair merged; shared broker/precheck follow-ups landed without authorizing I2 UAT or I3 dark Production execution |
| WC-092 | #425 (`b73338e`), #431 | Demo authentication UX and privacy-safe denial diagnostics merged; WC-093 subsequently preserved the route-backed identity behavior while finalizing the public/auth experience |
| WC-093 | #431 (`894a0d2`) | Founder-frozen public/auth experience finalization merged with responsive, theme, RTL, reduced-motion, enlarged-text and available-browser evidence |
| WC-094 | #432 (`549b382`), #435 (`9c500a6`) | Demo auth session/readiness repair merged, followed by progressive portal and logout-readiness repair; PR #436 adds the final CSP-safe Keycloak round-trip regression under WC-090 |
| WC-095 | #440 (`6c21bb3`), #444 (`c0d24a0`) | Universal employment lifecycle and DMA customer activation merged; proposed operating-envelope and portal-coherence architecture retains its approval gates |
| WC-096 | #441→#442 (`b747253`) | Conversational Customer Portal remediation merged with persistent interaction, authoritative relationship continuation and responsive qualification |
| WC-097 | #443 (`474a8bc`) | Marketplace acquisition experience merged with BP-owned Trial/Hire intent; onboarding, payment and activation remain separately gated |
| WC-098 | #445 (`2442873`) | Customer registration readiness merged; exact Demo/provider acceptance remains separate |
| WC-099 | #452→#454 (`ff09197d`) | Customer journey remediation and qualification safeguards merged; actual-cloud integrated journey remains separately gated |
| WC-100 | #449 (`ecda846b`) | Engineering validation efficiency controls merged in Shadow mode |
| WC-101 | #456 (`6b7fff2c`) | Founder-accepted Docker-only validation architecture delivered with WC-102 |
| WC-102 | #456 (`6b7fff2c`), #457 (`502f70b5`) | Docker-only validation control plane merged; follow-up repaired squash-sensitive gitleaks behavior |
| WC-103 | #459, #465, #469 (`818ec26`) | Multi-tenant authentication specification, implementation and catalog-managed Demo secret provisioning merged; real-provider acceptance remains deferred |
| WC-104 | #461→#462, #464, #466→#467 (`6e8b738`) | End-to-end runner supply, deterministic carry-forward evidence, paginated release lookup and optimized validation execution merged without activating selective enforcement |
| WC-105 | #470→#475 (`f80e885`) | Authentication, Guide, session, landing, concurrency, tenant-RLS and customer-journey repairs merged, followed by Codespaces preview, visitor Marketplace, session-integrity and Razorpay Hire checkout repairs |
| WC-106 | #476 (`b72d3e4`) | Unified Docker validation process merged with phase-aware catalog execution, exact-container preflight, run-scoped evidence, unchanged-failure retry blocking and Docker-hosted gate probes |
| WC-107 | #479 (`c7cd13c`) | Fundamental Login, Registration, Logout, Trial, Hire, payment-confirmation and My Agents continuation repairs merged across Web and Business Platform boundaries |
| WC-108 | #480 (`b55e132`) | Agentic validation operating model merged with independent runner, execution, candidate and evidence identities plus tiered validation authority |
| WC-109 | #481 (`604e725`) | Agentic validation control plane and bounded implementation-PR pilot merged; selective hosted enforcement remains unauthorized |
| WC-110 | #482 (`1fedf83`) | Product-owned validation scope restored; customer scenarios WC110-R005→R007 remain parked and cannot be represented as PASS |
| WC-111 | #483 (`a7d3c2c`) | Autonomous office specifications and fail-closed per-PR release-qualification control merged; protected Founder decisions and provider authority remain unchanged |

PRs are grouped by the Work Contract references in their bodies. A merged planning PR proves delivery
of the plan, not completion of future implementation tasks; rows above call implementation complete
only where an implementation PR merged.

---

## Closed Sprints

| WC | Title | Office | Version | Key Deliverable |
|---|---|---|---|---|
| WC-001 | Constitutional Knowledge Corpus | Constitutional Analyst | 0.1.0 | 97 ratified constitutional claims (C-001→C-100); knowledge/claims/ |
| WC-002 | Business Capability Map | Business Architect | 0.2.0 | 26 capabilities across 8 domains; customer + steward journey maps |
| WC-003 | Reference Architecture + C4 Diagrams | Enterprise Architect | 0.3.0 | Context, container, component diagrams; ADR-001→ADR-010; design principles |
| WC-005 | Data Architecture | Data Architect | 0.4.0 | Three-ledger Postgres schema; evidence state machine; RLS design |
| WC-006 | Phase 2 Readiness Sprint | Platform Architect | 0.5.0 | Infrastructure architecture; Docker Compose; Azure deployment topology |
| WC-007 | EA Skeleton Standard | Enterprise Architect | 0.6.0 | ADR-036 EA Skeleton; TIS/TMD schema; machine-readable sprint structure |
| WC-008 | Security Architecture | Security Architect | 0.7.0 | Threat model; mTLS cert strategy (ADR-007); JWT spec; network topology |
| WC-009 | Component Specifications | Solution Architect | 0.8.0 | API contracts; OpenAPI specs; component interaction patterns |
| WC-010 | Engineering Quality Standards | Enterprise Architect | 0.9.0 | CCT framework (65 CCTs); coding standards; ADR-013 CI/CD gate |
| WC-011 | Platform IT Expert — CE + BP Bootstrap | Platform IT Expert | 1.0.0 | Constitutional Engine gRPC scaffold; Business Platform REST scaffold |
| WC-012 | CE gRPC + PR FastAPI + AIR Python | Platform IT Expert | 1.36.0 | C-041 tool authorization evaluator; emergency stop latency CCT; PII injection guard |
| WC-013 | Platform Component Registry | Platform IT Expert | — | Component registry baseline; cross-service dependency map |
| WC-014 | Professional Runtime — PAAS Sessions | Platform IT Expert | 1.35.0 | PAAS session Temporal workflow; approval-gate engine; Emergency Stop WSS |
| WC-015 | AI Runtime — PSE + RAG + PII | Platform IT Expert | 1.36.0 | PSE tier router; RAG pipeline; PII injection guard (50/50 attack patterns blocked) |
| WC-016 | Web Application Scaffold | Platform IT Expert | — | Next.js 14 app scaffold; auth modal; landing page |
| WC-017 | Platform IT Expert Sprint 017 | Platform IT Expert | — | Service hardening; middleware; health checks |
| WC-018 | Platform IT Expert Sprint 018 | Platform IT Expert | — | Pipeline script baseline; CCT-PIPE-01/02 |
| WC-019 | Platform IT Expert Sprint 019 | Platform IT Expert | — | Integration tests; service boundary validation |
| WC-020 | EA Manifest + Skeleton Sprint | Enterprise Architect | — | ADR-036 EA skeleton; wbe_interfaces.py skeleton; sprint structure standardized |
| WC-021 | Platform Component Registry | Platform IT Expert | — | Component quick-ref; COMPONENT-QUICK-REF.md |
| WC-022 | Pipeline Upgrades Core | Platform IT Expert | 1.22.0 | Runner package extraction (4,034 → 1,572 lines); prompt caching (C-077) |
| WC-023 | Headers + Tools + DB | Platform IT Expert | — | Spec headers on all src/ files (C-059); tool declarations; DB migration baseline |
| WC-024 | CCT Verification | Platform IT Expert | — | CCT suite verified green; CI gate confirmed |
| WC-025 | WBE S1 — Scaffold + DB + Thread Catalog | Platform IT Expert | 1.32.0 | Billing Engine scaffold; thread catalog 87% coverage; DB schema |
| WC-026 | WBE S2 — Wallet Engine | Platform IT Expert | 1.31.0 | Wallet service; deposit/debit/balance; 22/22 tests 98.72% coverage |
| WC-027 | WBE S3 — Markup Engine | Platform IT Expert | 1.30.0 | Three-layer price derivation; C-089 margin floor; 33/33 tests 94.67% coverage |
| WC-028 | WBE S4 — Meter + Alert Engine | Platform IT Expert | 1.29.0 | Usage metering; threshold alerts; Temporal cron; pipeline v2 design |
| WC-029 | WBE S5 — Platform Procurement | Platform IT Expert | — | Provider spend ledger; runway projection; FA auto-generation |
| WC-030 | WBE S6 — Reconciliation | Platform IT Expert | 1.32.0 | Billing reconciliation engine; 288/288 tests; VERSION 1.32.0 |
| WC-031 | WBE Trial + Promotions Engine | Platform IT Expert | 1.33.0 | Trial lifecycle; promotions; TrialExpiryWorkflow Temporal; CCT-TRIAL-LAPSE-01 |
| WC-032 | AIR PSE Trial Override | Platform IT Expert | 1.34.0 | Redis trial override → LOCAL tier; CCT-TRIAL-02; 24/24 tests |
| WC-033 | BP Trial Lifecycle | Platform IT Expert | 1.35.0 | trial-start endpoint; C-023 phone gate; TrialExpiryWorkflow; 29/29 tests |
| WC-036 | UDCP Pipeline Engine | Platform IT Expert | 1.37.0 | PTR validation gate; Track 1 scaffolder; Track 2 polymorphic engine; UDCP orchestrator; 124/124 tests 90.93% coverage |
| WC-037 | Trust Layer S1 — Constitutional Audit Trail Sink | Platform IT Expert | 1.38.0 | WORM `audit_sink` evidence records; erasable `payload_store`; DPDPA Right-to-Erasure endpoint; CE 82/82 + BP 33/33 |
| WC-038 | Trust Layer S2 — Provider Registry + oauth-vault | Platform IT Expert | 1.39.0 | `oauth-vault` service (port 8130); Meta + OpenAI in Provider Registry; token never in any log; TL 26/26 91% coverage |
| WC-039 | Trust Layer S3 — CTG Library + AIR Refactor | Platform IT Expert | 1.40.0 | `ConstitutionalToolGateway` 9-step pipeline; CE before every LLM call; AIR PSE routes via CTG; TL 20/20 + AIR 22/22 |
| WC-040 | Skill Architecture S1 — Skill Catalog | Platform IT Expert | 1.41.0 | `content_publish@1.0.0` in catalog; Employment Contract `skills[]`; unknown skills 422 at hire; BP 44/44 |
| WC-041 | Skill Architecture S2 — Skill Runtime | Platform IT Expert | 1.42.0 | `SkillResolver`, `IntentCrystallizer`, `SessionExecutor`; C-041 tool gate + crystallizer gate; PR 20/20 |
| WC-042 | WBE-S7 — Single Onboarding Payment + Renewal Saga | Platform IT Expert | 1.43.0 | Razorpay onboarding order + webhook; DEMOWAOOAW/UATWAOOAW bypass; C-090 grandfather; RenewalFailureSaga; 350/350 tests |
| WC-043 | WBE-S8 — Reconciliation Full CCT Suite + Coverage Gate | Platform IT Expert | 1.44.0 | CCT-PREPAID-01 (`/buckets` reserve endpoint); CCT-SELFAUDIT-01 (discrepancy→halt→FA); 94% coverage; 361/361 tests |
| WC-049 | Platform State Reconciliation | Enterprise Architect | 1.44.0 | Canonical status baseline; component maturity taxonomy; agent/CCT evidence reconciliation; superseded strategy markers; R-025 approved |
| WC-050 | CCT, Traceability, and State Registry Closure | Enterprise Architect | 1.44.0 | 72-entry CCT catalogue; two billing C-059 corrections; canonical state derivation and drift gate; R-026 approved |
| WC-051 | Agent Domain Gap Registers | Enterprise Architect | 1.44.0 | Grooming-ready domain release gaps for DMA, Agriculture, Trading, and Private Tutor; R-027 approved |
| WC-052 | Agent Employment Program Skeleton | Enterprise Architect | 1.44.0 | GOAL-005; 6 customer-outcome epics; 43 thin stories; AEEC and 37 shared product gaps; R-028 approved |
| WC-053 | GOAL-005 Orchestration Decision Record | Enterprise Architect | 1.44.0 | Founder debate and decision; just-in-time institutional grooming; handoff to INST-013; R-029 approved |
| WC-054 | Goal Orchestrator Registry Reconciliation | Constitutional Analyst | 1.44.0 | INST-013 registry synchronized to 2026-07-27 ratification; CB-001 closed; R-030 approved |
| WC-055 | GOAL-005 Understanding and Classification | Goal Orchestrator | 1.44.0 | G-2 and G-3 approved by R-032/R-033; CB-002 closed; no implementation authority |
| WC-056 | GOAL-005 Specification Orchestration | Goal Orchestrator | 1.44.0 | D-01 through D-07 complete; R-035 through R-046; WC-057 through WC-060 ratified and unauthorized |
| WC-057 | AE-01 Employment Journey Foundation | Platform IT Expert | 1.45.0 | Durable relationship, canonical APIs, participant roles, and provisional authenticated PWA shell; R-076 approved; PRs #237/#238 and closure PR #262 merged |
| WC-058 | AE-01 Discover, Interview, Trial, and Configure | Platform IT Expert | 1.45.0 | Generic S01–S06 journey completed; R-078/R-079 approved; implementation PR #263 and reconciliation PR #264 merged |
| WC-059 | AE-01 Contract, Payment, and Activation | Platform IT Expert | 1.45.0 | Tier-4 contract/payment and exactly-once activation; R-083/R-084 approved; PR #265 merged as `b0dbe9c` |
| WC-060 | AE-01 Continuity, Evidence, and Stop | Platform IT Expert | 1.45.0 | WC-034 F5 continuity, Evidence Reader, and fail-safe Emergency Stop; R-087/R-088/R-089 approved; PR #268 merged as `95e0d91` |
| WC-061 | PROJECT_STATE Schema V2 Governance | Platform IT Expert | 1.45.0 | Compact versioned current-state interface with preserved recovery/history and parser compatibility; R-085 approved; merged to main through `11d3297` |
| WC-062 | WC-034 F6 Voice Interaction | Platform IT Expert | 1.45.0 | Governed reusable voice capture, transcription, correction, consent, retention, evidence, accessibility, and proportional F8; R-096/R-097/R-098 approved; PR #273 merged as `1a624d6` |
| WC-070 | Goal Orchestrator vNext Quality And Cost Controls | Goal Orchestrator | 1.45.0 | Ratified operating-model controls for evidence reuse, completeness, dependency impact, model escalation, and budgets; PR #276 merged as `6eb12d0` |
| WC-071 | GOAL-006 Cloud Delivery Intake And Planning | Goal Orchestrator | 1.45.0 | Goal registration, understanding, classification, and three-phase execution plan completed; implementation remained separately gated |
| WC-072 | GOAL-006 Phase 2 Offline Cloud Delivery | Platform IT Expert | 1.45.0 | Deterministic offline exact-six release, Terraform, recovery, supply-chain, and qualification package; 147/147 tests and 150/150 proofs; PR #284 merged as `f528114` |
| WC-073 | GOAL-006 Phase 3 Readiness Refinement | Goal Orchestrator | 1.45.0 | Planning-only Phase 3 readiness package approved by R-127; PR #286 merged as `9470136` |
| WC-074 | GOAL-006 Enterprise Delivery Addendum | Goal Orchestrator | 1.45.0 | Enterprise delivery control-plane and Phase 3 gate refinements approved by R-128; PR #287 merged as `bb51109` |
| WC-075 | GOAL-007 QA Institution And Test Champion Intake | Goal Orchestrator | 1.45.0 | QA institution Goal registration, classification, phased plan, and activation boundary; PR #291 merged as `0af7135` |
| WC-077 | Shared Identity Foundation | Platform IT Expert | 1.45.0 | Keycloak/BP shared identity foundation implemented across web, future mobile, and WhatsApp boundaries; PR #373 merged as `9b3163d`; provider/cloud activation separately gated |
| WC-078 | Public Acquisition Experience | Platform IT Expert | 1.45.0 | Server-rendered public acquisition routes, historical design migration, typed configuration/locales, SEO, consent and privacy-minimized acquisition implemented; PR #376 merged as `e20539b` |
| WC-079 | Agent Admission Contract | Platform IT Expert | 1.45.0 | Versioned professional admission lifecycle, deterministic conformance, and activation gate implemented; PR #381 merged as `4e2f73e` |
| WC-080 | Agent Runtime Adapter Contract v1 | Platform IT Expert | 1.45.0 | Runtime adapter contract, two-professional conformance path, qualification, and implementation delivered; PR #386 merged as `86c5714` |
| WC-081 | Foundation Environment Promotion And Freeze | Platform IT Expert | 1.45.0 | Lightweight workflow consolidation and strategy alignment merged in PR #388 as `72123e5`; preserved Demo/UAT evidence and dark-Production boundary |
| WC-082 | QA Maturity Backlog Grooming | Platform IT Expert | 1.45.0 | IB-031 groomed for Web/E2E assets, operational Gate 2, Gate 3 product qualification, and continuous quality improvement; PR #392 merged as `15bef3f`; implementation unauthorized |
| WC-083 | Route-Backed Authentication Dialog | Platform IT Expert | 1.45.0 | Route-backed sign-in dialog, return-to preservation, accessible interaction, and fail-closed auth entry points; PR #404 merged as `99d42da` |
| WC-084 | Auth Readiness And Customer Portal | Platform IT Expert | 1.45.0 | Auth-readiness and authenticated relationship workspace slice merged through PR #407 (`3496d11`); Section 9.2 Identity, Billing, Alerts/Data, Marketplace and later outcome owner contracts remain parked |
| WC-085 | WC-084 Remediation And Evidence Closure | Platform IT Expert | 1.45.0 | Customer-portal qualification, integration, and CI-readiness gaps remediated; PRs #408→#409 merged through `44afa9f` |
| WC-086 | Demo RBAC Propagation Retry | Platform IT Expert | 1.45.0 | Bounded Demo role-assignment propagation retry with authorization integrity preserved; PR #410 merged as `7c52238` |
| WC-087 | Agent Instance And Multi-Agent Foundation | Platform IT Expert | 1.45.0 | Immutable agent-instance identity, exact admission/version binding, same-type multi-instance isolation, and Demo secret follow-up; PRs #411→#412 merged through `0883d21` |
| WC-088 | Customer Multi-Agent And Skill Journey | Platform IT Expert | 1.45.0 | Canonical My Experts, relationship navigation, governed skill decisions, and distinct same-type agent state; PR #413 merged as `9228c09` |
| WC-092 | Demo Authentication Experience And Identity Handoff Repair | Platform IT Expert | 1.45.0 | Route-backed loading/navigation, customer-safe provider states and privacy-safe BP denial diagnostics; PR #425 merged as `b73338e` |
| WC-093 | Public And Authentication Experience Finalization | Platform IT Expert | 1.45.0 | Founder-frozen public hero, professional orbit and compact route-backed auth experience; PR #431 merged as `894a0d2` |
| WC-094 | Demo Authentication Session And Readiness Repair | Platform IT Expert | 1.45.0 | Session cleanup, provider-readiness recovery, branded loading and dedicated continuity HMAC delivery; PR #432 merged as `549b382`, with portal/logout follow-ups in PRs #435→#436 |
| WC-095 | Universal Agent Employment Lifecycle And DMA Customer Activation | Platform IT Expert | 1.45.0 | Reusable employment lifecycle and DMA activation merged through PRs #440/#444 |
| WC-096 | Conversational Customer Portal | Platform IT Expert | 1.45.0 | Persistent conversational workspace and authoritative continuation merged through PRs #441→#442 |
| WC-097 | Marketplace Acquisition Experience | Platform IT Expert | 1.45.0 | BP-owned professional detail and Trial/Hire intent merged in PR #443 |
| WC-098 | Customer Registration Readiness | Platform IT Expert | 1.45.0 | Broker-verified email, actor continuity, truthful SMS state and bounded recovery merged in PR #445 |
| WC-099 | Demo Customer Journey And Application Shell Remediation | Solution Architect / Platform IT Expert | 1.45.0 | Journey repairs and safeguards merged through PR #454; actual-cloud integrated acceptance remains gated |
| WC-100 | Engineering Validation Efficiency | Platform IT Expert | 1.45.0 | Change-aware Shadow validation and immutable evidence controls merged in PR #449 |
| WC-101 | Docker-Only Validation Architecture | Enterprise Architect | 1.45.0 | Founder-accepted architecture delivered with PR #456; no independent runtime component |
| WC-102 | Docker-Only Validation Control Plane | Platform IT Expert | 1.45.0 | Docker-only control plane merged in PR #456 with PR #457 follow-up |
| WC-105 | Authentication, Guide, Session And Landing Defect Repair | Platform IT Expert | 1.45.0 | Customer journey, Codespaces preview, session-integrity, visitor Marketplace and Razorpay Hire checkout repairs merged through PR #475 |
| WC-106 | Unified Docker Build And Test Process | Platform IT Expert | 1.45.0 | Phase-aware Docker validation, exact-container preflight and run-scoped evidence merged in PR #476 |
| WC-107 | Fundamental Customer Journey Integrity | Solution Architect / Platform IT Expert | 1.45.0 | Fundamental identity, Trial, Hire, payment-confirmation and My Agents journey integrity merged in PR #479 |
| WC-108 | Agentic Validation Operating Model | Enterprise Architect | 1.45.0 | Four-identity, four-tier validation operating model and governance amendments merged in PR #480 |
| WC-109 | Agentic Validation Control Plane Implementation And Pilot | Solution Architect / Platform IT Expert | 1.45.0 | Agentic validation control plane and bounded implementation-PR pilot merged in PR #481 |
| WC-111 | Autonomous Office Capability Upgrade | Enterprise Architect | 1.45.0 | Autonomous office specifications and fail-closed release-qualification control merged in PR #483 |

---

## Work Contract Index (generated — WC-081 onward)

Generated by `scripts/sync_platform_state.py` from each Work Contract file and the merged-PR delivery ledger
(`architecture/reference/work-contract-delivery-ledger.yaml`); never edit by hand. The status column repeats what
the Work Contract file itself states and can lag a merge; the last column lists merged pull requests on `main` whose
commits or branch name reference the Work Contract, which is the delivery evidence (a reference is not proof the
whole Work Contract is complete).

<!-- BEGIN GENERATED: work-contract-index -->
| WC | Title | Status recorded in the Work Contract | Merged PRs referencing it |
|---|---|---|---|
| WC-236 | Professional induction, business understanding and intelligence convergence across trial, direct hire and trial-to-hire (PROPOSED NUMBER; w… | **IMPLEMENTATION AUTHORISED BY THE FOUNDER (1 January 2027) within the scope below, after the bounded corrections in "Fo | #809, #808, #807, #805, #804, #803, #802 (IN PROGRESS: ledger rows open) |
| WC-235 | Unblock the native AI core and native AI experience: defects, root causes and fixes from synthetic testing (PROPOSED NUMBER) | **IMPLEMENTATION AUTHORISED BY THE FOUNDER (31 December 2026: "now i want you to implement this work contract").** Parti | #803, #802 (IN PROGRESS: ledger rows open) |
| WC-234 | Demo-only synthetic customer sign-in | **IMPLEMENTATION AUTHORISED BY THE FOUNDER (30 December 2026)** as a narrowly scoped change; the Founder's WC-233 closur | #790, #789, #788, #775, #778, #779, #786, #777, #776, #774 (IN PROGRESS: ledger rows open) |
| WC-233 | CI/CD optimization and engineering productivity transformation (PROPOSED NUMBER) | **APPROVED BY THE FOUNDER (30 December 2026) AS A STRATEGIC ENGINEERING PRODUCTIVITY INITIATIVE | #802, #775, #773, #772 (IN PROGRESS: ledger rows open) |
| WC-232 | AI-native customer experience transformation: one relationship across desktop, mobile web and WhatsApp (PROPOSED NUMBER) | **ADMISSION COMPLETE EXCEPT FINAL VISUAL APPROVAL | #770 (IN PROGRESS: ledger rows open) |
| WC-231 | Learning ledger free-text storage, selective erasure and reconciliation chain conformance (PROPOSED NUMBER; corrective contract coordinated… | **PREPARED FOR FOUNDER AUTHORISATION | #769, #768 (IN PROGRESS: ledger rows open) |
| WC-230 | Employment lifecycle and pro-rata billing conformance (PROPOSED NUMBER; corrective contract coordinated with WC-229) | **PREPARED FOR FOUNDER AUTHORISATION | #769, #768 (IN PROGRESS: ledger rows open) |
| WC-229 | DMA professional competency upgrade: recurring marketing work, measured and improved (NUMBER APPROVED, WD-37; REVISION 3) | **PREPARATION COMPLETE FOR INDEPENDENT IMPLEMENTATION-READINESS REVIEW - IMPLEMENTATION NOT AUTHORIZED.** No productive | #769, #768 (IN PROGRESS: ledger rows open) |
| WC-228 | DMA intelligence engineering: Wave 1 continuation, Increments A to D | IMPLEMENTATION AUTHORIZED by Founder direction "Consolidated DMA Intelligence Engineering Delivery" (2026-12-25): one Wo | #767, #766 (IN PROGRESS: ledger rows open) |
| WC-227 | Wave 1: Professional Intelligence And Employment Value | DRAFT FOR FOUNDER REVIEW - IMPLEMENTATION NOT AUTHORIZED | #764, #763, #762 (IN PROGRESS: ledger rows open) |
| WC-226 | Commercial And Operational Readiness For Paying Customers | **ARCHITECTURAL DIRECTION ACCEPTED BY THE FOUNDER (2026-12-22); IMPLEMENTATION NOT AUTHORIZED.** This contract grants no | #752 (IN PROGRESS: ledger rows open) |
| WC-225 | Common Professional Intelligence Engine For Employed Digital Professionals | **APPROVED FOR PHASED IMPLEMENTATION (Founder, 2026-12-22).** Pull requests B, A and C are authorised for the Platform I | #759, #758, #757, #756, #755, #754, #753, #751, #750, #748, #749, #747, #744, #746 (IN PROGRESS: ledger rows open) |
| WC-224 | First DMA Skill Outcome Proof: one owner-approved website correction, independently verified | **IMPLEMENTATION AUTHORIZED FOR MILESTONE A ONLY (Founder, 2026-12-21) | #744, #743, #742, #741, #740, #739 (IN PROGRESS: ledger rows open) |
| WC-223 | AI-Native Conversation, Live: the model reads, the agent verifies, the customer sees only exceptions | MERGED (#737, #738) by commit titles, PARTIAL: 7 of 13 PASS, 1 BLOCKED, 5 PLANNED; closure open | #754 (IN PROGRESS: ledger rows open) |
| WC-222 | AI-Native Completion: Model Everywhere, View As Customer, One Consent, Honest Addresses | MERGED (#736); implementation PARTIAL: 5 of 9 PASS, 4 BLOCKED; model path not live; closure open | #736 (IN PROGRESS: ledger rows open) |
| WC-221 | AI-Native Trial Recovery: Defects, Enhancements and Founder Screens | MERGED (#734); implementation PARTIAL: 11 of 16 PASS, 3 BLOCKED, 2 PLANNED, closure open | #734 (IN PROGRESS: ledger rows open) |
| WC-220 | AI-Native Trial: Evaluate The Business, Propose The Plan, Hire On Value | Merged (#727, #729-#733); 4 of 68 requirements PASS; Demo and approvals not witnessed; open | #733, #732, #731, #730, #729, #727 (IN PROGRESS: ledger rows open) |
| WC-219 | Inbox And Contact Book, Channel Executors, Environment Readiness And The Seven Skills They Release | Authority APPROVED in part; Implementation PARTIAL (PRs #718, #726); Verification PARTIAL; deployment not witnessed | #726, #718 (IN PROGRESS: ledger rows open) |
| WC-218 | Pictures, Instagram, Ads And The Seventeen Skills They Release | Authority APPROVED in part; Implementation PARTIAL (PRs #725, #726); Verification PARTIAL; deployment not witnessed | #726, #725 (IN PROGRESS: ledger rows open) |
| WC-217 | Publishing Hands: The Publish Pipeline, The Google Profile And Booking Executors, And The Ten Skills They Release | Authority APPROVED in part; Implementation PARTIAL (PRs #718, #724, #725); Verification PARTIAL; deployment not witnesse | #725, #724, #718 (IN PROGRESS: ledger rows open) |
| WC-216 | Rules And Scheduler: Policy Checks And Slot Planning | Authority APPROVED in part; Implementation PARTIAL (PR #723); Verification PARTIAL; deployment not witnessed | #723 (IN PROGRESS: ledger rows open) |
| WC-215 | Trusted Approval For Publishing: Engine Hardening And The Artifact, Evidence And Scope Acts | Authority APPROVED in part; Implementation PARTIAL (PR #722); Verification PARTIAL; deployment not witnessed | #722 (IN PROGRESS: ledger rows open) |
| WC-214 | First-Release Skills: Know Where I Stand, Plan And Offer (Nine Skills) | Authority APPROVED in part; Implementation PARTIAL (PRs #721, #722, #723); Verification PARTIAL; deployment not witnesse | #723, #722, #721 (IN PROGRESS: ledger rows open) |
| WC-213 | Owner Memory And Loop: Connections, Context, Improvement Ledger, Owner Messages And Proposal Approval | Authority APPROVED in part; Implementation PARTIAL (PRs #720, #721); Verification PARTIAL; deployment not witnessed | #739, #721, #720 (IN PROGRESS: ledger rows open) |
| WC-212 | Skill Engine: Tool Loop, Governed Inference, Credit Guard And Observation | Authority APPROVED in part; Implementation PARTIAL (PRs #719, #718); Verification PARTIAL; deployment not witnessed | #754, #719, #718 (IN PROGRESS: ledger rows open) |
| WC-211 | DMA Mesh Decision Record And Build Packs, Batch 2 | **DOCUMENTATION ONLY.** No implementation is authorized by this contract | #739, #717 |
| WC-210 | DMA Mesh Build Packs, Batch 1: Groups A, F, D, H, K, N | **DOCUMENTATION ONLY.** No implementation is authorized by this contract | #717 |
| WC-209 | Solution Architecture Section On The DMA Working Papers Hub | **DOCUMENTATION ONLY.** No implementation is authorized by this contract | #717 |
| WC-208 | DMA Mesh Promotion Into Reference Architecture And ADR Requests | **DOCUMENTATION ONLY.** No implementation is authorized by this contract | #716 |
| WC-207 | DMA Working Papers On The Public Blog | **IMPLEMENTATION AUTHORIZED by the Founder in the current session (2026-12-10)**, limited to the stories in Authority An | #715 (IN PROGRESS: ledger rows open) |
| WC-206 | Digital Marketing Agent Brainstorm Record And Handover To The Chief Solution Architect | **DOCUMENTATION ONLY.** No implementation is authorized by this contract | #714 |
| WC-205 | Agent Workbench Repaint: Who Am I, Our Business With Account Connections, Goals, Performance, And A Name Of The Customer's Choice | **IMPLEMENTATION AUTHORIZED by the Founder in the current session (2026-12-08)**, limited to the stories in Authority An | #713, #712 (IN PROGRESS: ledger rows open) |
| WC-204 | Fixes From The Demo Synthetic Customer Walk, And Landing Page Polish | **IMPLEMENTATION AUTHORIZED by the Founder in the current session (2026-12-08)**, limited to the stories in Authority An | #711, #709 (IN PROGRESS: ledger rows open) |
| WC-203 | Portal Appearance Saved To The Account, First-Visit Welcome And Guide Cards | **IMPLEMENTATION AUTHORIZED by the Founder in the current session (2026-12-08)**, limited to the stories in Authority An | #710, #709, #708 (IN PROGRESS: ledger rows open) |
| WC-202 | Portal Layout Choices, Shared Edit Surface And Written Guide | **IMPLEMENTATION AUTHORIZED by the Founder in the current session (2026-12-08)**, limited to the stories in Authority An | #708 (IN PROGRESS: ledger rows open) |
| WC-201 | Portal Layout System: One Look For Every Signed-In Person | **IMPLEMENTATION AUTHORIZED by the Founder in the current session (2026-12-08)**, limited to the stories in Authority An | #707 (IN PROGRESS: ledger rows open) |
| WC-200 | Customer Portal Skins And Customer Palette | **IMPLEMENTATION AUTHORIZED by the Founder in the current session (2026-12-07)**, limited to the customer portal after s | #706 (IN PROGRESS: ledger rows open) |
| WC-199 | Generic Social Platform Connections: Connect, Test, Fetch, Keep, Post, Measure | **IMPLEMENTED IN FORWARD-FIX MODE, AWAITING FOUNDER REVIEW AND MERGE.** Written on the Founder's direction of 2026-12-06 | #705, #704, #703, #702, #701, #700 (IN PROGRESS: ledger rows open) |
| WC-198 | Founder Models Registry And Customer Model Picker | **IN BUILD in the same pull request as WC-197, on the Founder's direction of 2026-12-05 ("Models contract and wiring goe | #700, #698 (IN PROGRESS: ledger rows open) |
| WC-197 | Customer Portal, Conversation And Workbench Redesign | **DRAFT FOR FOUNDER REVIEW - IMPLEMENTATION NOT AUTHORIZED.** Founder answers to Q1 to Q8 are recorded below (2026-12-05 | #705, #700, #699, #698 (IN PROGRESS: ledger rows open) |
| WC-196 | Channel Parity: One Plan On Web And WhatsApp, Proved With Synthetic Switch Testing | **BUILT, Demo read-back pending.** Built in one pull request on 2026-12-03 after the Founder's go in the same session (" | #700, #697, #696, #695, #694, #693, #691, #690, #689 (IN PROGRESS: ledger rows open) |
| WC-195 | Customer Workbench: Calendar, Text Pages And Guided Conversation | **IN BUILD (Founder authorized the whole contract as one slice in one pull request on 2026-12-03, with Docker testing ru | #700, #694, #687 (IN PROGRESS: ledger rows open) |
| WC-194 | Public Page Polish, Sign-Out To Home, And Search Basics | BUILT and tested in Docker; the Demo view waits for a Founder-started deployment (implementation authorized by the Found | #686 (IN PROGRESS: ledger rows open) |
| WC-193 | Public Home Page Replacement With The Approved Midnight Template | BUILT and tested in Docker (home route, public header and footer, tests, measurements); the Demo view waits for a Founde | none recorded |
| WC-192 | Relinked Customer Restore And Account Close | BUILT and tested in Docker together (restore); account close NOT built, see Open Questions; the live proof is a Founder- | none recorded |
| WC-191 | Professional Reply Evidence Recorded By The Constitutional Engine | BUILT and tested in Docker together; the live proof is a Founder-started deployment followed by one Trial message on Dem | none recorded |
| WC-190 | Returning Customers, Secret Visibility And Demo Revisit Checks | BUILT and tested in Docker together; the live proof is a Founder-started deployment followed by the Demo revisit walk (s | none recorded |
| WC-189 | Release Qualification Must Not Fail On An Unpinned Transitive Dependency | BUILT and tested in Docker; no live step is needed (test runner only) | none recorded |
| WC-188 | Demo Walk 4 - Defects After The WC-187 Deployment, Start/Stop Image Source And Test Script Drift | DRAFT FOR FOUNDER REVIEW | #694 (IN PROGRESS: ledger rows open) |
| WC-187 | Live Hire walk on Demo, forward fixes | IN PROGRESS | #679 (IN PROGRESS: ledger rows open) |
| WC-186 | Hire End To End: Customer And Founder Journeys, Groomed For Production Readiness | BUILT IN ONE PULL REQUEST AT THE FOUNDER'S REQUEST (all stories except those listed as not built or partial in "Implemen | #678 (IN PROGRESS: ledger rows open) |
| WC-185 | The Founder Switches On The Six Starter Components | BUILT and tested in Docker; live read-back needs a Founder-started deployment | #675 (IN PROGRESS: ledger rows open) |
| WC-184 | A Static Miss Must Cost Seconds, Not A Precheck Run | BUILT and tested in Docker; no live step is needed (a process change) | #677, #675 (IN PROGRESS: ledger rows open) |
| WC-183 | Demo Hire Walk: Defects Found Before Any Customer Saw A Price | IN PROGRESS | #677, #676, #675 (IN PROGRESS: ledger rows open) |
| WC-182 | Demo Walk 3: Defects After The WC-181 Deployment | IN PROGRESS | #732, #675 (IN PROGRESS: ledger rows open) |
| WC-181 | Demo Trial Walk 2: Defects After The WC-180 Deployment | OPEN | #671 (IN PROGRESS: ledger rows open) |
| WC-180 | Demo Live Walk Defects After WC-179 (Synthetic Customer End-To-End) | OPEN | none recorded |
| WC-179 | Customer Login And Founder Login Defects | OPEN | #669, #668, #667 (IN PROGRESS: ledger rows open) |
| WC-178 | Demo Live Journey Defects Found By Synthetic Customers | OPEN | #666, #665 (IN PROGRESS: ledger rows open) |
| WC-177 | Deployment Time Reduction, Phase 4: A Database Update Path And Faster Application Stages | IMPLEMENTED ON MAIN (pull requests #661, #662, #664, #666 merged) | #772, #664, #662, #661, #660 (IN PROGRESS: ledger rows open) |
| WC-176 | Registration, Trial, Hire And Customer Pages To Full Extent | GROOMED, AWAITING FOUNDER REVIEW OF SCOPE AND THE SIX FOUNDER DECISIONS | #663, #658 (IN PROGRESS: ledger rows open) |
| WC-175 | Demo Registration, Trial, Hire And Founder Screen Defects | DRAFT FOR FOUNDER REVIEW - IMPLEMENTATION NOT AUTHORIZED | #659, #657, #656, #655 (IN PROGRESS: ledger rows open) |
| WC-174 | Agent Operation: Modes, Calendar And The DMA Journey (Agent Operation Track, Milestone AO-M1) - GROOMED | **GROOMED 2026-11-26 (documents only).** The build is not authorized | #759, #739, #717, #687, #650, #649 (IN PROGRESS: ledger rows open) |
| WC-172 | Safe To Charge Real Customers (Roadmap Iteration 5, Milestone M5) - GROOMED | **BUILT (application stories of Epics L, T and M and the code parts of U and G), pending the single Docker validation pa | #651, #648, #647, #645 (IN PROGRESS: ledger rows open) |
| WC-171 | Agent Navigation, Alerts And Oversight (Roadmap Iteration 4, Milestone M4) - GROOMED | **BUILT, pending the single Docker validation pass and Founder review.** The Founder authorized the build in the session | #648, #645 (IN PROGRESS: ledger rows open) |
| WC-170 | Agent Execution Instructions | accepted when the Founder merges the WC-170 grooming pull request. | #717, #645, #643, #640 (IN PROGRESS: ledger rows open) |
| WC-169 | Paid Hire And Connected Accounts (Roadmap Iteration 2, Milestone M2) | IN PROGRESS (documents and database grants) | #645, #642, #641, #640 (IN PROGRESS: ledger rows open) |
| WC-168 | Operator Console Works On Demo (Roadmap Iteration 1, Milestone M1) | IMPLEMENTATION_AUTHORIZED | #654, #640 (IN PROGRESS: ledger rows open) |
| WC-167 | Acceptance Demo Readiness (Founder Admin, Connections, Pricing And Enablement) | IMPLEMENTATION_AUTHORIZED | #640, #638, #637, #636, #635 (IN PROGRESS: ledger rows open) |
| WC-166 | Foundation Plan Identity On A Cache Miss | IMPLEMENTATION_AUTHORIZED | #634 (IN PROGRESS: ledger rows open) |
| WC-165 | Acceptance Secret Seeding And Demo Enablement | IMPLEMENTATION_AUTHORIZED | #631 (IN PROGRESS: ledger rows open) |
| WC-164 | Dedicated Acceptance Key Vault | IMPLEMENTATION_AUTHORIZED | #630 (IN PROGRESS: ledger rows open) |
| WC-163 | Acceptance Coverage, Telemetry Witness And Closed Boundaries | IMPLEMENTATION_AUTHORIZED | #629 (IN PROGRESS: ledger rows open) |
| WC-162 | Customer Journey Acceptance Slice 2: Publish | IMPLEMENTATION_AUTHORIZED | #628 (IN PROGRESS: ledger rows open) |
| WC-160 | Customer Journey Acceptance Slice 1 Content | IMPLEMENTATION_AUTHORIZED | #627 (IN PROGRESS: ledger rows open) |
| WC-159 | Synthetic Acceptance Tenant Support | IMPLEMENTATION_AUTHORIZED | #693, #637 (IN PROGRESS: ledger rows open) |
| WC-158 | Customer Journey Acceptance Harness Core | IMPLEMENTATION_AUTHORIZED | #627 (IN PROGRESS: ledger rows open) |
| WC-157 | Customer Journey Acceptance Architecture | DRAFT FOR FOUNDER REVIEW - ARCHITECTURE ONLY - IMPLEMENTATION NOT AUTHORIZED | #626 |
| WC-156 | Validation Runner Image Pull Retry | IN PROGRESS | #625 (IN PROGRESS: ledger rows open) |
| WC-155 | Release Qualification Lane Scope Defect | IN PROGRESS | #624 (IN PROGRESS: ledger rows open) |
| WC-154 | Exact-Head Evidence Reuse And Compulsory PR Preparation Path | IN PROGRESS | #623 (IN PROGRESS: ledger rows open) |
| WC-153 | Owner-Link Probe Identity And Warm Private Listeners | IN PROGRESS | #622 (IN PROGRESS: ledger rows open) |
| WC-152 | Platform State And Process-Control Currency | IMPLEMENTED - FOUNDER REVIEW PENDING | #621 (IN PROGRESS: ledger rows open) |
| WC-151 | WID Leaf Issuer Root-Key Read Defect | IN PROGRESS | #620 (IN PROGRESS: ledger rows open) |
| WC-150 | Private Listener Start-Up Defect And Start-Up Guard | IN PROGRESS | #619 (IN PROGRESS: ledger rows open) |
| WC-149 | Paid Provider Consumption And Customer Account Connection | IN PROGRESS | #700, #635, #618 (IN PROGRESS: ledger rows open) |
| WC-148 | Founder Provider And Credential Registry Screen | IN PROGRESS | #617 (IN PROGRESS: ledger rows open) |
| WC-147 | Cloud Workload Credential Issuance For Demo, UAT And Production | IMPLEMENTED - FOUNDER REVIEW PENDING | #616 (IN PROGRESS: ledger rows open) |
| WC-146 | Demo Deployment Time Reduction, Phase 3 | IMPLEMENTED - FOUNDER REVIEW PENDING | #613 (IN PROGRESS: ledger rows open) |
| WC-145 | CI Image Layer Cache Reuse | IMPLEMENTED - FOUNDER REVIEW PENDING | #611 (IN PROGRESS: ledger rows open) |
| WC-144 | Founder Pricing Screen Defects And Honest Unavailable State | IMPLEMENTED - FOUNDER REVIEW PENDING | #614 (IN PROGRESS: ledger rows open) |
| WC-143 | Reuse Of An Unchanged WC-124 Database Authority Chain | IMPLEMENTED - FOUNDER REVIEW PENDING | #612 (IN PROGRESS: ledger rows open) |
| WC-142 | Demo Deployment Time Reduction, Phase 2 | IMPLEMENTED - FOUNDER REVIEW PENDING | #610 (IN PROGRESS: ledger rows open) |
| WC-141 | Digest-Gated Reuse Of PR Validation On Merge To Main | SCOPED - implementation not started | #772, #609 (IN PROGRESS: ledger rows open) |
| WC-140 | Demo Deployment Time Reduction | IMPLEMENTED - FOUNDER REVIEW PENDING | #608 (IN PROGRESS: ledger rows open) |
| WC-139 | CI Speed Policy Enforcement And Routing | IMPLEMENTED - FOUNDER REVIEW PENDING | #607 (IN PROGRESS: ledger rows open) |
| WC-138 | CI Validation Speed-Up | IMPLEMENTED - FOUNDER REVIEW PENDING | #606 (IN PROGRESS: ledger rows open) |
| WC-137 | Platform Access And Environment Feature Settings | IMPLEMENTED - FOUNDER REVIEW PENDING | #605 (IN PROGRESS: ledger rows open) |
| WC-136 | Common Agent Workbench, Spend Accounts And Pricing Engine | IMPLEMENTED - FOUNDER REVIEW PENDING; EXACT-HEAD CI QUALIFICATION OPEN (WC136-R045) | #604, #603 (IN PROGRESS: ledger rows open) |
| WC-135 | Visitor Conversation, Lead Capture And Simulated Customers | IMPLEMENTED AND DEPLOYED TO DEMO - RETROSPECTIVE PR FOR FOUNDER REVIEW (see Implementation And Evidence Record) | #602, #601 (IN PROGRESS: ledger rows open) |
| WC-134 | Durable Batching, Offering Metering And Shared Spend Work Component | IMPLEMENTATION WORK COMPONENT; NOT A COMPLETION, PR, DEPLOYMENT OR LIVE-ACCEPTANCE CLAIM | #717, #652, #641, #600, #599, #597, #595, #594, #593, #592, #591, #590, #589 (IN PROGRESS: ledger rows open) |
| WC-133 | WhatsApp-First Registration And Web Registration Repair | IMPLEMENTATION AUTHORIZED; REPOSITORY REGRESSIONS VALIDATED; PR GATES AND LIVE ACCEPTANCE PENDING | #588, #587, #586, #585, #584, #583, #582, #581, #580, #579, #578, #577 (IN PROGRESS: ledger rows open) |
| WC-132 | Clean Sign-Out, Deploy-Window Safety And Azure Runtime Noise | LOCALLY QUALIFIED - session-authorized implementation complete; exact-head PR | #573, #572, #571 (IN PROGRESS: ledger rows open) |
| WC-131 | Install Pinned Azure CLI Extensions On The Deploy Runner | LOCALLY QUALIFIED - Founder review/merge pending. | #570 (IN PROGRESS: ledger rows open) |
| WC-130 | Verify Release Images From The Environment ACR | LOCALLY QUALIFIED AND LIVE DRY-RUN PASSED - Founder review/merge pending. | #569 (IN PROGRESS: ledger rows open) |
| WC-129 | Refresh Keycloak Replicas After Demo Realm Import | LOCALLY QUALIFIED, DEMO SIGN-IN RESTORED LIVE - Founder review/merge pending. | #568 (IN PROGRESS: ledger rows open) |
| WC-128 | Runner-Stack ACR For Broker And Cleanup Control Images | LOCALLY QUALIFIED, LIVE-DEPLOYED TO DEMO RUNNER STACK - Founder review/merge pending. | #567 (IN PROGRESS: ledger rows open) |
| WC-127 | ACR Image Mirror And Image Home Choice | LOCALLY QUALIFIED AND LIVE-PROBED - exact-head PR preparation and Founder review/merge pending. | #566 (IN PROGRESS: ledger rows open) |
| WC-126 | Safe Web Server Failure Logging | LOCALLY QUALIFIED - exact-head PR preparation and Founder review/merge pending. | #604, #565 (IN PROGRESS: ledger rows open) |
| WC-125 | AI Office Cost And Effectiveness Analysis | GOVERNANCE IMPLEMENTATION IN PROGRESS — NOT UNIVERSAL RUNTIME ENFORCEMENT | #548 (IN PROGRESS: ledger rows open) |
| WC-124 | Demo Deployment Remediation Plan | LOCAL QUALIFICATION COMPLETE - PR PREPARATION IN PROGRESS | #767, #695, #692, #660, #640, #612, #595, #570, #564, #563, #562, #561, #560, #559, #558, #557, #556, #555, #554, #553, #552, #551, #550, #549, #547, #546, #545, #544, #541, #536, #535, #534, #533, #531, #528, #526, #524, #523, #522 (IN PROGRESS: ledger rows open) |
| WC-123 | Authentication and Authorization Simplification Implementation | AUTHOR REVIEW PASS - AUTHZ-GATE-01 RESOLVED - IMPLEMENTATION AUTHORITY REQUIRED | #767, #733, #710, #700, #699, #641, #564, #518, #516, #512, #511, #510, #509, #508, #507, #506 (IN PROGRESS: ledger rows open) |
| WC-122 | Authentication and Authorization Simplification | AUTHOR CANDIDATE - IMPLEMENTATION BLOCKED | #506 (IN PROGRESS: ledger rows open) |
| WC-121 | Customer Engagement Workspace Implementation | AUTHOR REVIEW PASS - SPECIALIST-INTEGRATED CANDIDATE FOR FOUNDER REVIEW - IMPLEMENTATION BLOCKED | #516, #515, #514, #513, #512, #503, #502 (IN PROGRESS: ledger rows open) |
| WC-120 | Channel-Neutral Conversation And WhatsApp Implementation | CURRENT-SESSION IMPLEMENTATION AUTHORIZED - DEMO SCOPE INCLUDED; EXACT PROTECTED INPUTS AND CANDIDATE QUALIFICATION PEND | #697, #641, #577, #576, #575, #574, #501, #500 (IN PROGRESS: ledger rows open) |
| WC-119 | Authentication Session Account-Switch Recovery | IMPLEMENTATION AUTHORIZED - SOURCE, TESTS, AND UNMERGED PR | #497 (IN PROGRESS: ledger rows open) |
| WC-118 | DMA Packages C/D/E Paid Demand, Search, Lifecycle, And Advanced Capabilities | CANDIDATE FOR FOUNDER REVIEW - IMPLEMENTATION, DEPLOYMENT, PROVIDER CONNECTION, EXTERNAL ACTION, CUSTOMER TRAFFIC, AND A | #496, #495 (IN PROGRESS: ledger rows open) |
| WC-117 | DMA Packages B1/B2 Content Production, Social Publication, And Measurement | FOUNDER ACCEPTED - CURRENT-SESSION IMPLEMENTATION AUTHORIZED 2026-10-09 - DEPLOYMENT, PROVIDER CONNECTION, PUBLICATION, | #494, #493 (IN PROGRESS: ledger rows open) |
| WC-116 | DMA Package A Employment Conformance Implementation | FOUNDER ACCEPTED - CURRENT-SESSION IMPLEMENTATION AUTHORIZED 2026-10-09 - ACTIVATION UNAUTHORIZED | none recorded |
| WC-115 | Conversational Employment Protocol Implementation | FOUNDER-AUTHORIZED FOR IMPLEMENTATION - PROTOCOL ACTIVATION AND DEPLOYMENT UNAUTHORIZED | #489, #488, #487 (IN PROGRESS: ledger rows open) |
| WC-114 | Conversational Employment Solution Contract | FOUNDER-ACCEPTED CANDIDATE 2 - IMPLEMENTATION AUTHORIZED UNDER WC-115 - PROTOCOL ACTIVATION UNAUTHORIZED | #488, #486 |
| WC-113 | Conversational Employment Workspace And Agent Conformance | EA PACKAGE PASS - FOUNDER REVIEW PENDING - IMPLEMENTATION AND AGENT-PROTOCOL ACTIVATION UNAUTHORIZED | #488, #486, #485 |
| WC-112 | Customer Access And Agent Acquisition Integrity | DRAFT EVOLVING WORK CONTRACT - FROZEN COMPONENT IMPLEMENTATION AUTHORIZED 2026-10-06 - DOWNSTREAM CONFLICTED REQUIREMENT | #484 (IN PROGRESS: ledger rows open) |
| WC-111 | WC-111-autonomous-office-capability-upgrade | DONE - specification upgrade and author review complete | #483 (IN PROGRESS: ledger rows open) |
| WC-110 | Product Validation Qualification Repair | IMPLEMENTATION AUTHORIZED - CUSTOMER SCENARIOS PARKED | #481, #482 (IN PROGRESS: ledger rows open) |
| WC-109 | Agentic Validation Control Plane Implementation And Pilot | AUTHORIZED - IMPLEMENTATION IN PROGRESS - HOSTED SELF-PILOT PENDING | #481, #482 (IN PROGRESS: ledger rows open) |
| WC-108 | Agentic Validation Operating Model | ARCHITECTURE AND GOVERNANCE DOCUMENTATION PASS COMPLETE - IMPLEMENTATION NOT AUTHORIZED | none recorded |
| WC-107 | Fundamental Customer Journey Integrity | IMPLEMENTATION AUTHORIZED - NOT YET QUALIFIED | #629, #479 (IN PROGRESS: ledger rows open) |
| WC-106 | Unified Docker Build And Test Process | IMPLEMENTATION AUTHORIZED - UNMERGED PR ONLY | #478, #476 (IN PROGRESS: ledger rows open) |
| WC-105 | Authentication, Guide, Session, And Landing Defect Repair | IMPLEMENTATION AUTHORIZED - LOCAL SOURCE, TESTS, PREVIEW, AND UNMERGED PR | #475, #474, #473, #472, #471, #470 (IN PROGRESS: ledger rows open) |
| WC-104 | End-to-End Docker Runner Supply And Cache Reuse | IMPLEMENTATION AUTHORIZED | #468, #467, #464, #462, #461 (IN PROGRESS: ledger rows open) |
| WC-103 | Multi-Tenant Authentication Journeys | IMPLEMENTATION LOCALLY QUALIFIED - EXTERNAL ACCEPTANCE DEFERRED | #469, #465, #459 (IN PROGRESS: ledger rows open) |
| WC-102 | Docker-Only Validation Control Plane | ACCEPTED BY FOUNDER - IMPLEMENTATION AUTHORIZED 2026-09-19 | #456 (IN PROGRESS: ledger rows open) |
| WC-101 | Docker-Only Validation Architecture | DONE - FOUNDER ACCEPTED 2026-09-19 | #456 |
| WC-100 | Engineering Validation Efficiency | IMPLEMENTATION AUTHORIZED - Founder instruction in the 2026-09-18 continuous working conversation | #544, #543, #542, #541, #540, #539, #538, #537, #451, #450, #449 (IN PROGRESS: ledger rows open) |
| WC-099 | Demo Customer Journey And Application Shell Remediation | ITERATION 2 IMPLEMENTATION AUTHORIZED - LOCAL ENGINEERING QUALIFIED | #454, #453, #452, #448, #447 (IN PROGRESS: ledger rows open) |
| WC-098 | Customer Registration Readiness | IMPLEMENTATION AUTHORIZED - SOURCE, TESTS, EVIDENCE, AND UNMERGED PR | #445 |
| WC-097 | Marketplace Acquisition Experience | IMPLEMENTATION AUTHORIZED - ENGINEERING QUALIFIED | #444, #443 |
| WC-096 | Conversational Customer Portal | ENGINEERING QUALIFIED - FOUNDER REVIEW AND MERGE PENDING | #442, #441 |
| WC-095 | Universal Agent Employment Lifecycle And DMA Customer Activation | FOUNDER APPROVED - IMPLEMENTATION AUTHORIZED 2026-09-15 | #446, #444, #440 |
| WC-094 | Demo Authentication Session And Readiness Repair | IMPLEMENTATION AUTHORIZED - SOURCE, TESTS, DEMO DEPLOYMENT CANDIDATE, AND UNMERGED PR | #432 |
| WC-093 | Public And Authentication Experience Finalization | IMPLEMENTATION AUTHORIZED FOR CURRENT SESSION; FUTURE VISUAL CHANGE REQUIRES FOUNDER AUTHORIZATION | #431 |
| WC-092 | Demo Authentication Experience And Identity Handoff Repair | IMPLEMENTATION AUTHORIZED FOR CURRENT SESSION; CLOUD MUTATION NOT AUTHORIZED | #425 |
| WC-091 | Environment Readiness And Data Continuity | I1 IMPLEMENTED - AUTHOR REVIEW PASS - FOUNDER PR REVIEW PENDING | #552, #518, #504, #424, #423, #422 |
| WC-090 | Facebook Login Enablement And Google Readiness Repair | IMPLEMENTATION AUTHORIZED - LOCAL AND DEMO ONLY | #436, #435, #433, #429, #428, #426, #421, #420, #419, #418, #417 |
| WC-089 | DMA Thin Vertical Slice And Agent Image Proof | FOUNDER ACCEPTED - EXACT-SEVEN RELEASE/DEPLOYMENT CODE AND LOCAL DOCKER VALIDATION AUTHORIZED FOR 2026-09-15 SESSION; PR | #439, #438, #415 |
| WC-088 | Customer Multi-Agent And Skill Journey | ENGINEERING QUALIFIED - PR PENDING | #414, #413 |
| WC-087 | Agent Instance And Multi-Agent Foundation | IMPLEMENTED - PR PENDING | #412, #411 |
| WC-086 | Demo RBAC Propagation Retry | IN PROGRESS | #410 |
| WC-085 | Start-Here Handover | UNRECORDED | #507, #409, #408 |
| WC-084 | Authentication Readiness And Customer Portal Delivery Plan | PLAN AND PROTOTYPE HANDOFF CANDIDATE; RUNNABLE IMPLEMENTATION NOT AUTHORIZED | #407, #406, #405 |
| WC-083 | Route-Backed Authentication Dialog | IMPLEMENTED - PR validation pending | #416, #404 |
| WC-082 | QA Maturity Backlog Grooming | DONE - backlog grooming and PR preparation only | none recorded |
| WC-081 | Foundation Environment Promotion And Freeze | IMPLEMENTATION COMPLETE - FOUNDER REVIEW | #621 |
<!-- END GENERATED: work-contract-index -->

---

## EA Architecture Sprints (Non-Execution — 2026-08-06)

| Session | Office | Commit | Deliverables |
|---|---|---|---|
| EA-2026-08-06 | Enterprise Architect (INST-004) | `b934481`, `13e8ae5` | ADR-042 (Provider Registry + CTG), ADR-043 (Skill Architecture), ADR-044 (Audit Trail Sink), C4 container diagram v0.12.0, WC-037→041, 13 new CCTs, IB-024/025 |
| GO-2026-08-06 | Goal Orchestrator (INST-013) | `80f41f8` | IB-024/025 ratified, GOAL-WC037 registered, SPRINT_STATE_MACHINE → WC-037 AUTHORIZED |

---

## Platform Build Layers vs. Sprint Coverage

| Layer | Component | Coverage | WCs |
|---|---|---|---|
| L0 Constitutional | CE, Evidence First, Emergency Stop, DCM | ~90% | WC-011→015, WC-012 |
| L1 Execution | UDCP, PTR Gate, PAAS, AIR, Compile Gate | ~95% | WC-022→024, WC-036 |
| L2 Trust | Provider Registry, oauth-vault, CTG, Token Refresh | ✅ 100% DONE | WC-037→039 |
| L3 Business | WBE S1–S8 implemented and tested; AIR/BP end-to-end integration remains partial | ~90% repository evidence | WC-025→033, WC-042→043 |
| L4 Skill Architecture | Skill Catalog, Skill Runtime, Intent Crystallizer | ✅ 100% DONE | WC-040→041 |
| L5 Interface | Hybrid application, employment journey, shared identity, public acquisition, authentication, marketplace and customer portal | WC-107 merges the fundamental Login, Registration, Logout, Trial, Hire, payment-confirmation and My Agents continuation contract; real-provider, exact-release, Apple/email and session-management acceptance remain gated | WC-034 and WC-057→062; WC-077→078; WC-083→085; WC-090; WC-092→099; WC-103; WC-105; WC-107; WC-064→069 commercial governance remains separately gated |
| L6 Agent Admission And Runtime | Versioned admission, runtime adapters, immutable instances, multi-agent navigation, governed skill decisions, and DMA Release 1 | Admission, adapter, instance, multi-agent and exact-seven DMA Release 1 implementation are merged; provider/cloud execution and customer acceptance remain separately gated | WC-079→080; WC-087→089 |
| L7 Cloud Delivery | Offline release foundation, Demo/UAT promotion, workflow consolidation, dark-Production handover | Phase 2, Demo, and UAT complete; P3-EX11 handover pending; Production apply and activation prohibited | WC-071→074; active WC-076; WC-081 consolidation |
| L8 Quality Evolution | QA institution planning, Docker validation and agentic qualification controls | QA backlog grooming, unified Docker validation and the agentic validation operating model/control plane are merged; WC-110 customer scenarios and selective hosted enforcement remain gated | WC-075; WC-082; WC-100→104; WC-106; WC-108→110 |
