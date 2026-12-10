# WC-208 - DMA Mesh Promotion Into Reference Architecture And ADR Requests

## Record Control

| Field | Value |
|---|---|
| Work Contract | WC-208 |
| Office | Chief Solution Architect (Office 05) |
| Status | **DOCUMENTATION ONLY.** No implementation is authorized by this contract |
| Founder assignment | Current conversation, 2026-12-10: memo "Solution design for the Digital Marketing Agent (DMA) mesh", deliverable 1 (Promotion), and the Founder answers "Approved: proceed as a documented deviation, ROADMAP.md untouched", "Create WC-208 for deliverable 1 only; one new WC per later deliverable" and "Sync to origin/main and start a new branch ib/208/dma-mesh-promotion" |
| Roadmap note | Not an item of `ROADMAP.md`. The Founder approved the deviation in writing in this conversation (FR-006). `ROADMAP.md` is not edited. WC-168 to WC-173 are not used |
| Baseline | `origin/main` at `5a8d4b5e` |
| Constitutional basis | C-031, C-059 |

## Why This Contract Exists

WC-206 handed the DMA brainstorm to the Chief Solution Architect. The brainstorm is a proposal that lives under `strategy/`. The Solution Architect decomposes reference architecture and may not decompose a proposal. This contract promotes what can be promoted into `architecture/reference/` and raises an ADR request for every decision that needs the Enterprise Architect, so that no mesh rule is left only in `strategy/`.

## Authority And Scope

In scope:

1. `architecture/reference/components/dma-platform-mesh-reference.md`: the trust boundary rules, the 14 groups with owners and existing seams, the shared envelope, the skill unit standard as an extension of ADR-043, observation and executor rules, the credit guard as an extension of ADR-034, consent and policy, inbox and contact record, improvement ledger, the error vocabulary and the conformance case registry.
2. `architecture/reference/components/dma-platform-mesh-adr-requests.md`: requests REQ-01 to REQ-09 to the Enterprise Architect, with the overlap finding, options, a recommendation for each, and what each blocks.

Out of scope, each needing its own Founder authorization:

| Not done here | Why |
|---|---|
| Creating or amending an ADR, or editing `adr/ADR-INDEX.md` | Enterprise Architect office (C-031) |
| Any file under `src/`, `web/`, `infrastructure/` or `tests/` | No runnable code is authorized |
| OpenAPI contracts, data tables, events, reuse map, slice plan, production readiness | Deliverables 2 to 5, each with its own Work Contract |
| Any price, allowance, margin or legal reading | Founder, Business Architect and counsel decisions |
| Editing `strategy/dma-brainstorm/`, `ROADMAP.md`, Class 1 documents or WC-168 to WC-173 | Not permitted or not authorized |

## Deliverables

1. The two documents above, linked to each other and to the handover.
2. A list in the pull request body of what the Founder must decide (REQ-01 call path, REQ-05 boost against C-056).

## Definition Of Done

- Every mesh rule R1 to R11 and each of the 14 groups is in `architecture/reference/` or has a raised request.
- Every overlap with an accepted ADR is named, and no new decision is stated as if accepted.
- Every claim cited was read in `knowledge/claims/` (10 December 2026).
- The repository Docker validation for documentation passes, and the platform state refresh and the PR preparation script pass.

## Stops

Stop and raise to the Founder if: a rule needs a credential in DMA; a rule contradicts a ratified ADR or the constitution (REQ-05 is the candidate); a price or limit has no basis in the cost model; counsel is needed.

## Risks And Honest Limits

- The call-direction finding (REQ-01) changes the shape of every group contract. Deliverable 2 stays transport-neutral until it is decided.
- Owners proposed in the group table are the Solution Architect's decomposition and are confirmed or changed by the requests.
- Repository facts were read on 10 December 2026. Nothing was run against Demo.
