# WC-209 - Solution Architecture Section On The DMA Working Papers Hub

## Record Control

| Field | Value |
|---|---|
| Work Contract | WC-209 |
| Office | Chief Solution Architect (Office 05) |
| Status | **DOCUMENTATION ONLY.** No implementation is authorized by this contract |
| Founder assignment | Current conversation, 2026-12-10: "extend same model with home page having clear link of solution architecture artifacts which have mappings with enterprise architecture outcomes and you do similar analysis in your domain ... updated codespace url ... solution design section and current prs mapping and pending tasks as per your plan" |
| Roadmap note | Not an item of `ROADMAP.md`. Same written Founder approval of the deviation as WC-208 (2026-12-10). `ROADMAP.md` is not edited |
| Baseline | Branch `ib/208/dma-mesh-promotion` (WC-208, PR #716) on `origin/main` at `5a8d4b5e` |
| Constitutional basis | C-059 |

## Why This Contract Exists

The Enterprise Architect office published its brainstorm as linked static pages under `strategy/dma-brainstorm/`. The Chief Solution Architect needs the same kind of reviewable pages: a home that maps each Enterprise Architect outcome to the solution artifact that answers it, an analysis, and the plan with pull request mapping and pending tasks. WC-206 scoped that folder, so a change to it needs its own contract (C-059).

## Authority And Scope

In scope, all under `strategy/dma-brainstorm/`: `solution-architecture.html`, `sa-analysis.html`, `sa-plan.html`, `doc.html` (a viewer for repository documents), `sa-data.js`, `sa-common.js`, `sa.css`, a hub link and button in `index.html`, and rows in `README.md`.

Out of scope: any file under `src/`, `web/`, `infrastructure/` or `tests/`; any change to a Class 1 document, `ROADMAP.md`, an ADR or `adr/ADR-INDEX.md`; Demo deployment; the other Enterprise Architect pages (only the hub gains links).

## Deliverables

1. A solution architecture home with the Enterprise Architect outcome to solution artifact map, linked from the hub.
2. An analysis page: ranked findings, call-direction options, ADR overlap, group readiness computed from the skill data, recommended order.
3. A plan page: deliverables D1 to D5, pull request mapping, pending tasks, requests to the Enterprise Architect, slice plan S0 to S6.

## Validation

The page scripts run in Docker (Node) against a stub page, with link and cross-reference checks. The pages are served for Founder review on the Codespaces URL. No host Python or host interpreter is used for validation.

## Risks And Honest Limits

- The pages are served by `WC-207` on the public web image once deployed. They hold requests to the Enterprise Architect and finding text; the Founder decides whether the new pages follow the existing publication decision.
- The viewer reads repository documents only when the repository is served beside the pages; otherwise it links to GitHub.
- Status words follow the pull requests as of 10 December 2026 and are updated by editing `sa-data.js`.
