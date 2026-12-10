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

Exceptions authorized by the Founder on 2026-12-10, which supersede the exclusions of an ADR, `adr/ADR-INDEX.md` and `strategy/dma-brainstorm/` above: (1) a single-pass, read and write session of the Enterprise Architect office, which created `adr/ADR-061-content-safety-scanner-for-generated-media.md` (Status PROPOSED), its session record `architecture/reference/components/dma-mesh-ea-decisions-2026-12-10.md` and one row in `adr/ADR-INDEX.md`; (2) "update your pages on codespace and when we plan PR, we push those pages as well so they land on demo portal", which authorizes changes to `strategy/dma-brainstorm/` (the solution architecture pages, including the build packs and the reviews) under WC-209 and WC-211. The ADR-INDEX count line ("60 ADRs") is one behind and is for the Enterprise Architect to correct.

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
