# WC-210 - DMA Mesh Build Packs, Batch 1: Groups A, F, D, H, K, N

## Record Control

| Field | Value |
|---|---|
| Work Contract | WC-210 |
| Office | Chief Solution Architect (Office 05) |
| Status | **DOCUMENTATION ONLY.** No implementation is authorized by this contract |
| Founder assignment | Current conversation, 2026-12-10: "we need to produce it at that clarity and granularity so platform it expert will not drift when implementing it", "yes, please prepare a plan and proceed accordingly, dont ask me for sequence etc" (start with groups A and F), and "i am good with your recommendations" (REQ-01 and REQ-05) |
| Roadmap note | Not an item of `ROADMAP.md`. Same written Founder approval of the deviation as WC-208 (2026-12-10). `ROADMAP.md` is not edited |
| Baseline | Branch `ib/209/solution-architecture-section` (WC-209) on `ib/208/dma-mesh-promotion` (WC-208, PR #716) |
| Constitutional basis | C-031, C-059 |

## Why This Contract Exists

WC-208 promoted the mesh rules and raised the decisions. The Platform IT Expert needs, per API group, a pack it can build from without inventing design: the wire contract, states, classes and files, errors, requirements with one test each, rollout and rollback, open decisions and a done oracle. This contract delivers those packs for the six groups with no blocking decision, in the order below.

## Plan

| Order | Pack | Why this order | Status in this record |
|---|---|---|---|
| 1 | A Skill invocation and the tool loop | Every other group is reached through it | Written |
| 2 | F Approvals of the exact version | Joins A to the existing WC-170 artifact lifecycle | Written |
| 3 | D Inference for skills | First tool the loop needs after observation; prompt layers | Written |
| 4 | H Connections | Needed before any executor; builds on `ICustomerConnectionInterface` | Written |
| 5 | K Scheduler and publishing queue | Needed before the first executor runs | Written |
| 6 | N Owner notifications | Carries the approval digest to the owner | Written |

Each pack has the same sections: record control, what exists (verified by path) and what changes, wire contract, states, classes and files, identity and security, errors, observability, requirements each with a test and where it runs in Docker, conformance cases carried unchanged, rollout and rollback, open decisions and stops, done oracle. Each requirement identifier is `G<letter>-R<number>`.

## Authority And Scope

In scope: `architecture/reference/components/dma-group-*-build-pack.md`, the v1.1 tool-loop overlay and schema under `architecture/reference/api-specs/`, and this contract with its ledger.

Out of scope, each needing its own Founder authorization: any file under `src/`, `web/`, `infrastructure/` or `tests/`; an ADR or `adr/ADR-INDEX.md`; any change to `strategy/dma-brainstorm/` (the Founder asked on 2026-12-10 that the working-paper pages not change until he asks); groups B, C, E, G, I, J, L, M (they wait for REQ-02, REQ-04, REQ-06, REQ-07); deployment.

## Definition Of Done

- Each pack names every file a builder creates or edits and cites only paths that exist or are marked new.
- Every requirement has one test and a Docker location.
- The overlay and schema parse, and the schema validates its own examples.
- Findings that change an earlier statement are recorded in the pack that found them.

## Stops

Stop and raise if a design needs DMA to hold a credential, open a connection, store state between calls or return side effects; if a rule contradicts a ratified ADR or the constitution; if a price or limit has no basis; if counsel is needed.

## Risks And Honest Limits

- The packs bind only after the Enterprise Architect records REQ-01 as an ADR; until then they are candidates.
- Class names and defaults are marked as proposals or placeholders in each pack.
- Pack F found that the approval path is mostly built by WC-170; the mesh blueprint page row for group F is out of date and is corrected when the Founder next lets the pages change.
- REQ-10 (exception-only approval) is raised to the Enterprise Architect in pack F.
