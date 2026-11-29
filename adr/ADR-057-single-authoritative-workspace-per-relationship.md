# ADR-057 - Single Authoritative Workspace Per Relationship

**Status:** PROPOSED - awaiting Founder acceptance (the Founder reviews through the pull request)
**Date:** 2026-11-29
**Decision owner:** Enterprise Architecture (INST-004)
**Authorization:** Founder-requested bounded architect call, 2026-11-29, after the Demo live walk on branch `ib/180/demo-live-walk-forward-fixes`
**Work Contract:** none assigned; the Solution Architect decomposes any implementation contract after acceptance
**Constitutional basis:** C-002, C-003, C-023, C-034, C-049, C-059, C-063
**Drivers:** AD-004 (Multi-Tenant Data Isolation), AD-009 (Security by Design), AD-013 (Conversational Configuration Completeness)
**Preserved decisions:** ADR-003, ADR-051, ADR-052; `agent-experience-platform-architecture.md` sections 6.1, 6.3, 6.6, 6.12
**Clarifies:** ADR-051 sections 1 and 6 (does not amend them)

## Context

ADR-051 section 1 gives each Employment Relationship "one authoritative Business Platform relationship workspace", and
CEW-FIT-02 requires exactly one. No specification names who creates the first workspace version, when, or from what.

A live walk on Demo (2026-11-29, verified by logs and database reads) showed the consequence. After a successful Trial
(relationship `TRIAL_ACTIVE`; billing, wallet and Professional Runtime Trial all correct) `business.employment_workspace_versions`
held zero rows. `EmploymentWorkspaceSnapshot` is read by the Workbench projection, but its only writer `RegisterWorkspace`
has no production caller. The Workbench therefore reported the workspace and the agent's experience declaration as "not
available yet", Induct, Goals and Operations stayed locked, and no Skill could be offered.

Several workspace-like things also exist in code: the authoritative `EmploymentWorkspaceSnapshot` (BP), the Workbench
projection, the Relationship Workspace controller, the Customer Engagement Workspace, and the Professional Runtime
`RelationshipExecutionStore`. The Founder's concern is that the workspace is essential to the privacy and secure isolation of
each customer's playground, and that a customer must be able to START ANYWHERE (web, WhatsApp, later mobile) and meet the
same relationship, conversation and truth. Several playgrounds per customer would be a design flaw.

## Decision (proposed)

1. **One authoritative workspace.** Exactly one authoritative employment workspace exists per (tenant, relationship). The
   Business Platform owns it, consistent with ADR-051 section 6 ("Business Platform owns public relationship, readiness,
   plan, goal, workboard and command truth") and ownership matrix section 9 of `conversational-employment-workspace.md`.
2. **Everything else is a projection or an owner source.**
   - The Workbench projection, the Relationship Workspace and the Customer Engagement Workspace are READ PROJECTIONS of
     the authoritative workspace plus owner projections (WBE money, Professional Runtime execution, Constitutional Engine,
     domain adapter). They never hold, create or repair relationship truth. Their retirement path is already decided in
     `agent-experience-platform-architecture.md` 6.3 (compatibility shim, then retire at W7); this ADR does not re-decide it.
   - The Professional Runtime `RelationshipExecutionStore` is an OWNER SOURCE for execution truth (ADR-051 section 6;
     `relationship-workspace-bp-owner-contract.md` section 6), not a second workspace.
   - **Option B ("read the Professional Runtime's workspace instead of a BP workspace") is REJECTED.** It would place
     readiness, plan and goal truth under the execution owner, give each customer a second playground, and contradict
     ADR-051 section 6 and CEW-FIT-02; execution facts reach the customer only through BP validation.
3. **Lifecycle.** Version 1 is created by the Business Platform in the SAME BP-owned transaction that admits the relationship
   for Trial or Hire. Its content derives from the admitted agent version's manifest and experience declaration: protocol
   state per ADR-051, readiness "induction not started", no plan. Creation is idempotent on (tenant, relationship). It adds
   no authority and no new C-034 state. Cross-owner admission steps keep their existing contracts and reconciliation.
4. **Backfill and self-healing.** For any `ACTIVE` or `TRIAL_ACTIVE` relationship found without a workspace, the Business
   Platform creates version 1 once, through the same idempotent path, before serving a read. It logs the repair (C-049, C-059)
   and never overwrites or rewrites an existing version. If creation is impossible (for example the admitted agent version
   has no experience declaration) the projection states that honestly (C-049); it does not fabricate content.
5. **Isolation invariants.** The workspace is tenant-keyed and protected by row security; no cross-tenant read exists;
   cross-tenant and inaccessible outcomes are indistinguishable (CEW-FIT-18); a beneficiary or delegate sees only their
   audience projection (`agent-experience-platform-architecture.md` 6.3); no client ever supplies workspace content, tenant
   or authority (ADR-052 item 4).
6. **Channel invariant (start anywhere).** Web, WhatsApp and the future mobile app resolve to the SAME workspace and
   conversation identity through the Business Platform facade (ADR-052 items 1-2; section 6.8: mobile needs no new endpoint).
   A channel never creates, forks, repairs or caches workspace truth. This restates CEW-FIT-02 and CEW-FIT-10.
7. **Durability of owner sources.** Execution state that a projection depends on must be durable and recoverable from an
   owner store. **Risk recorded:** the Professional Runtime `RelationshipExecutionStore` is held in process memory today.
   A later contract must close it. This ADR names the invariant only and does not decide the design.
8. **Specification anchor.** `conversational-employment-workspace.md` section 9A states rules 3-5 as the specification that
   Business Platform code implements and cites under C-059.

## Alternatives Considered

| Alternative | Decision |
|---|---|
| A. Business Platform creates the workspace at admission, with idempotent self-healing | Accepted: one owner, one identity, repairs existing relationships |
| B. Business Platform reads the Professional Runtime's workspace instead | Rejected: second playground per customer; moves relationship truth to the execution owner; breaks ADR-051 section 6 |
| C. Create the workspace lazily on first Workbench read only | Rejected as the primary path: a read must not be the creator of truth and relationships admitted but never read stay inconsistent; kept only as the self-healing path in rule 4 |
| D. Let each channel or projection create its own state when absent | Rejected: forks truth per channel and violates CEW-FIT-02 and CEW-FIT-10 |
| E. Let the client post an initial workspace | Rejected: violates ADR-052 item 4 and C-063 |

## Consequences

**Positive:** locked Workbench phases become reachable after admission; one isolation boundary per customer; channel parity
follows from identity, not from synchronisation.
**Negative:** admission gains one more BP-local write; backfill touches existing rows once; durability of the Professional
Runtime store becomes an explicit open obligation.

| Risk | Control |
|---|---|
| Backfill overwrites a real version | Create-if-absent only; version 1 never rewritten; fitness F3 |
| Repair hides a systematic admission defect | Every repair is logged and counted; a non-zero rate after rollout is a defect signal |
| Admitted agent version lacks a declaration | Honest "not available" projection (C-049); no invented content |
| Execution state lost on restart | Invariant in rule 7; later contract |

## Architecture Fitness Checks

| ID | Check |
|---|---|
| F1 | After a Trial or Hire admission, exactly one workspace version 1 exists for (tenant, relationship) |
| F2 | Two tenants never read each other's workspace; a cross-tenant request is indistinguishable from a missing one |
| F3 | A second admission, or a repeated self-heal, is a no-op and leaves existing versions unchanged |
| F4 | The Workbench projection reports no "workspace not available" limitation for an admitted relationship whose agent version declares an experience |
| F5 | The same relationship resolves to one workspace and conversation identity from web and WhatsApp (CEW-FIT-02, CEW-FIT-10) |

## Reversibility

Before acceptance, this ADR may be rejected or amended with no runtime effect. After acceptance, the creation path is additive;
removing it returns to the unconstructed-workspace state and requires a superseding ADR naming relationship migration.

## Decisions Not Made Here

The durable design of Professional Runtime execution state; the retirement date of the legacy projections (decided in
`agent-experience-platform-architecture.md` section 9); the exact manifest-to-version-1 mapping, which the Solution Architect
specifies from the existing `ValidateWorkspace` contract.

## Implementation Boundary

This ADR authorizes no endpoint, schema, migration, code or deployment. Implementation requires a Work Contract that cites
section 9A of `conversational-employment-workspace.md`.
