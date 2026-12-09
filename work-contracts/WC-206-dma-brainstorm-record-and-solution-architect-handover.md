# WC-206 - Digital Marketing Agent Brainstorm Record And Handover To The Chief Solution Architect

## Record Control

| Field | Value |
|---|---|
| Work Contract | WC-206 |
| Office | Enterprise Architect (Office 04) |
| Status | **DOCUMENTATION ONLY.** No implementation is authorized by this contract |
| Founder assignment | Current conversation, 2026-12-09: "write detailed note for chief solution architect to onboard on this huge exercise we did ... create pr for all these good items", and "yes" to writing this one short contract for the pull request |
| Roadmap note | Not an item of `ROADMAP.md` (Founder Resolution FR-006). `ROADMAP.md` is not edited |
| Baseline | `origin/main` at `ed82bcba` |
| Constitutional basis | C-059 |

## Why This Contract Exists

The Founder and the Enterprise Architect office spent several sessions brainstorming the Digital Marketing Agent (DMA): customer needs, the skills that meet them, the three packages, long-lead outside dependencies, an API mesh between the DMA image and the platform, cost and price guidance, and a delivery path. The result is a set of linked static pages. The Chief Solution Architect needs one place to start from. C-059 requires every change to trace to a Work Contract, so this contract records the change.

## Authority And Scope

In scope: the files under `strategy/dma-brainstorm/`, that is the hub `index.html`, its `README.md`, the brainstorm pages, the skill data files, the cost model, the mesh blueprint and contracts, the delivery path, and `HANDOVER-TO-SOLUTION-ARCHITECT.md` with its viewer page.

Out of scope, and each needing its own Founder authorization:

| Not done here | Why |
|---|---|
| Any file under `src/`, `web/`, `infrastructure/` or `tests/` | No runnable code is authorized. The pages are static documents |
| Promoting any mesh rule or skill standard into `architecture/reference/` or an ADR | That is the first task of the Solution Architect, and an ADR needs the Enterprise Architect office |
| Changing the real pricing screen | The Founder said "no code change now" |
| Putting the pages on Demo or linking them from the public blog | Needs a Founder decision on authorization and on which pages may be public, because the pages hold margins, pricing guidance, legal notes and a partner request for proposal |
| Editing `ROADMAP.md`, Class 1 documents, or the reserved numbers WC-168 to WC-173 | Not permitted without the Founder's written approval |

## Deliverables

1. The brainstorm pages and data, committed on one branch with relative links so they open from the repository without a server.
2. `HANDOVER-TO-SOLUTION-ARCHITECT.md`: the Founder decisions, what to promote to reference architecture and ADRs first, what is where and why, objectives and outcomes, who uses them, reuse of existing platform seams, conflicts and risks, and stop conditions.
3. A viewer page for the handover and links from the hub and the README.

## Validation

Each page script was run in Docker (Node) against a stub page, including the JSON checks of the mesh scenarios, the skill pages and the plan checks. The handover viewer was run against the real markdown. No host Python or host interpreter was used. The pull request body records the exact commands and results.

## Risks And Honest Limits

- Estimates for activity per skill, speed and review lifts, and test accuracy are placeholders until the pilot test pack runs.
- Candidate package prices do not meet the suggested margin floor. The pages show fit prices as guidance for the Founder, not as a decision.
- Counsel is not engaged. The questions for counsel are collected, not answered.
- The pages are internal. They must not be published without the Founder's decision on confidentiality.
