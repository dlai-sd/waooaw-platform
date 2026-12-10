# WC-211 - DMA Mesh Decision Record And Build Packs, Batch 2

## Record Control

| Field | Value |
|---|---|
| Work Contract | WC-211 |
| Office | Chief Solution Architect (Office 05) |
| Status | **DOCUMENTATION ONLY.** No implementation is authorized by this contract |
| Founder assignment | Current conversation, 2026-12-10: "you analyse points on behalf of me and i am good with your proposal", "so here and now onward - you analyse it getting my founder shoes and document your proposal and proceed with it" |
| Roadmap note | Not an item of `ROADMAP.md`. Same written Founder approval of the deviation as WC-208. `ROADMAP.md` is not edited |
| Baseline | Branch `ib/210/dma-mesh-build-packs` (WC-210) on `ib/209/solution-architecture-section` (WC-209) on `ib/208/dma-mesh-promotion` (WC-208, PR #716) |
| Constitutional basis | C-031, C-059 |

## Why This Contract Exists

The Founder delegated the open points to the Chief Solution Architect, to be analysed in the Founder's role and recorded. The decisions unblock the groups that waited on them. This contract records the decisions and delivers the batch 2 build packs.

## Plan

| Order | Item | Depends on |
|---|---|---|
| 0 | Decision record `dma-mesh-decision-record.md` (FD-1 to FD-22, launch defaults, Founder actions that cannot be delegated) | None |
| 1 | Pack C Observation gateway | FD-10, FD-19 |
| 2 | Pack M Credit guard on the WC-170 spend chain | FD-15, FD-16 |
| 3 | Pack I Consent and policy | FD-17, FD-18, FD-19 |
| 4 | Pack G Executors (Instagram publish first; boost held) | FD-2, FD-10, FD-12 |
| 5 | Pack E Media gateway | FD-10, FD-19 |
| 6 | Packs J, B, L Inbox and contact record, context, ledger | FD-20, FD-21, FD-22 |

Each pack follows the section pattern of WC-210. Requirement identifiers are `G<letter>-R<number>`.

Status in this record: the decision record and packs C, M, I, G, E, B and L (written together) and J are written. Reading the code found two built lifecycles (WC-174 Agent Operation and WC-170 real work), a built agent intake (`ProposeAsync`), an existing lead aggregate (contract section 7.5) and the WBE offering-usage chain; decision FD-23 and REQ-12 reconcile the lifecycles, and packs F and K carry a reconciliation addendum. REQ-13 (content safety scanner) is raised in pack E.

## Authority And Scope

In scope: `architecture/reference/components/dma-mesh-decision-record.md`, `dma-group-*-build-pack.md` for the groups above, and this contract with its ledger.

Out of scope, each needing its own authority: any file under `src/`, `web/`, `infrastructure/` or `tests/`; an ADR or `adr/ADR-INDEX.md`; any change to `strategy/dma-brainstorm/` (the Founder asked on 2026-12-10 that the working-paper pages stay as they are until he asks); a legal opinion; a published price; deployment; provider activation; spend.

Exceptions authorized by the Founder on 2026-12-10, which supersede the exclusions of an ADR, `adr/ADR-INDEX.md` and `strategy/dma-brainstorm/` above: (1) a single-pass, read and write session of the Enterprise Architect office, which created `adr/ADR-061-content-safety-scanner-for-generated-media.md` (Status PROPOSED), its session record `architecture/reference/components/dma-mesh-ea-decisions-2026-12-10.md` and one row in `adr/ADR-INDEX.md`; (2) "update your pages on codespace and when we plan PR, we push those pages as well so they land on demo portal", which authorizes changes to `strategy/dma-brainstorm/` (the solution architecture pages, including the build packs and the reviews) under WC-209 and WC-211. The ADR-INDEX count line ("60 ADRs") is one behind and is for the Enterprise Architect to correct. (3) Four further single-pass office sessions on 2026-12-10, started on the Founder's "yes please" to the plan for resolving every non-Founder open item: Enterprise Architect (created `adr/ADR-062` to `adr/ADR-068`, all PROPOSED, seven rows in `adr/ADR-INDEX.md` and `dma-mesh-ea-batch-2-2026-12-10.md`), Business Architect (`dma-mesh-ba-image-vendor-2026-12-10.md`), Platform Architect (`dma-mesh-platform-architect-2026-12-10.md`) and Platform IT Expert, documentation only (`dma-mesh-it-expert-facts-2026-12-10.md`, `dma-mesh-draft-wc-graph-version-move.md`, `dma-mesh-draft-wc-ce-hardening.md`); plus the counsel brief draft `dma-mesh-counsel-brief-draft.md` (a draft for the Founder to send, not legal advice). Their results are carried into the packs ("1a" sections), the decision record, the requests list, the start-here page and the pages. The tool-loop schema now makes `L1` and `L2` optional echoes (ADR-064). (4) The Founder's instruction of 2026-12-10 (\"prepare pr later after handover memo and i want all contracts ie per slice\", \"S0 shall contain Graph version move and Constitutional Engine hardening contracts\") authorizes `strategy/dma-brainstorm/HANDOVER-TO-PLATFORM-IT-EXPERT.md` and the nine slice Work Contracts `WC-212` to `WC-220` with their ledgers (documentation only, `DRAFT FOR FOUNDER REVIEW`, none authorized for implementation); the two reviewed drafts for the Graph move and the Constitutional Engine hardening moved into `WC-213` and `WC-214`. (5) The Founder's instruction to plan the MVP, the dependencies and sizable contracts, and to simulate the plan before his review, authorizes `architecture/reference/components/dma-mesh-mvp-and-work-contract-plan.md` and `dma-mesh-sequencing-analysis-and-decision.md` (plans for review; they change no contract until approved). (6) The Founder's "ok good, proceed" (2026-12-10) authorizes `architecture/reference/components/dma-skill-pack-template.md`, the three skill packs `dma-skills-wave-1-pack.md`, `-2-` and `-3-` (written by single-pass subagent sessions, documentation only), the conversation layer pack `dma-group-o-conversation-layer-build-pack.md` (the Founder's direction that a common layer routes, voices and directs every skill, built first in the engine) and its request REQ-14 in `dma-platform-mesh-adr-requests.md`, the two component specifications `dma-mesh-spec-graph-version-move.md` and `dma-mesh-spec-ce-hardening.md`, and the eight re-cut Work Contracts `WC-212` to `WC-219` with ledgers, which replace the nine earlier drafts. (7) The Founder's "progress on pending skills packing in work contract" (2026-12-10) authorizes `dma-skills-wave-4-pack.md` to `dma-skills-wave-7-pack.md` and `dma-executors-pack.md` (single-pass subagent sessions, documentation only), the regeneration of `WC-217` to `WC-219` with their ledgers, and the corrected release steps in the sequencing decision. (8) The Founder's instruction to get clarification from the Enterprise Architect and Business Architect in a single focused pass (2026-12-10) authorizes two single-pass sessions: `dma-mesh-ea-batch-3-2026-12-10.md` with `adr/ADR-069`, `ADR-070` and `ADR-071` (PROPOSED) and the `adr/ADR-INDEX.md` rows, and `dma-mesh-ba-batch-2-2026-12-10.md`; the application of their decisions to the packs, schema, overlay, reference documents and decision record (FD-26 to FD-34, FA-10 to FA-18); the 20 counsel questions CQ-BA-1 to CQ-BA-20 in `dma-mesh-counsel-brief-draft.md`; and the regenerated `WC-212` to `WC-219` with their ledgers.

## Definition Of Done

- The decision record states each decision, its basis and what would reopen it, and lists what the delegation does not cover.
- Each pack cites only paths that exist or are marked new, and every requirement has one test and a Docker location.
- No pack lowers a constitutional floor.

## Stops

Stop and raise if a design needs DMA to hold a credential, open a connection, store state or cause an effect; if a rule contradicts a ratified ADR or the constitution; if a price or limit has no basis in the cost model; if counsel is needed.

## Risks And Honest Limits

- The decisions are the Chief Solution Architect's analysis in the Founder's role, recorded under delegation. The Founder can reverse any of them.
- Constitutional readings and ADRs still need the Enterprise Architect and counsel.
- Launch defaults are placeholders until the replay and the pilot measure them.
