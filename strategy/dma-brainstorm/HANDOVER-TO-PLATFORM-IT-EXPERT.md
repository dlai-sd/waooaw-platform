# Handover to the Platform IT Expert: the DMA mesh build

**From:** Chief Solution Architect (Office 05, INST-005), Founder session of 10 December 2026
**To:** Platform IT Expert (Office 10, INST-010)
**Status:** documentation only. It authorizes no implementation. Each Work Contract named below needs its own current-session Founder authorization (BOOTSTRAP implementation gate: a Work Contract, an issue or a priority label is not authorization).
**Where the specification lives:** `architecture/reference/components/` (thirteen build packs, three skill packs and the template, two component specifications, the decision record, the sequencing decision, the start-here page), `architecture/reference/api-specs/` (the tool-loop wire contract), `adr/ADR-061` to `ADR-068`, and `work-contracts/WC-212` to `WC-220`.

---

## 1. Read this first (two minutes)

The Enterprise Architect handed the Digital Marketing Agent (DMA) brainstorm to the Chief Solution Architect. The Chief Solution Architect decomposed it, without redesigning it, into 14 API groups (A to N), 14 mesh build packs with 319 requirements (A to O), **seven skill packs with 608 requirements covering all 42 skills**, an **executors pack with 73 requirements** (Google profile, email, ads and boost, booking and payment, replies and WhatsApp), one wire contract and **eight Work Contracts**, sequenced engine-first (see `architecture/reference/components/dma-mesh-sequencing-analysis-and-decision.md`). Each requirement has one test and a Docker location. You build from those. You do not design.

The rule that holds everywhere: **DMA proposes, the platform executes.** DMA never holds a provider or model credential, never calls out, and returns proposals with empty side effects. Professional Runtime is its only caller. When DMA needs something it says so (`WAITING_TOOLS`) and the platform does it.

## 2. Read in this order

| # | Document | Why |
|---|---|---|
| 1 | This memo | Fixed decisions, contract map, how to work, when to stop |
| 2 | `architecture/reference/components/dma-mesh-implementation-start-here.md` | Gates, build order, Docker commands, settings keys, infrastructure |
| 3 | `architecture/reference/components/dma-mesh-decision-record.md` and `dma-mesh-sequencing-analysis-and-decision.md` | FD-1 to FD-25, the Founder-only actions, and why the work is in this order |
| 4 | The Work Contract you are authorized for, then each pack, specification and skill pack it names | The pack text is the specification; the contract is the authority to build it |
| 4a | `architecture/reference/components/dma-skill-pack-template.md`, `dma-skills-wave-1-pack.md` to `-7-pack.md` and `dma-executors-pack.md` | What a skill is in the mesh, the specification of all 42 skills and of five executors |
| 5 | `adr/ADR-061` to `ADR-068` | The binding records (approved by the Founder on 2026-12-10; the Enterprise Architect records them Accepted) |
| 6 | `architecture/reference/components/dma-mesh-it-expert-facts-2026-12-10.md` and `dma-mesh-platform-architect-2026-12-10.md` | Provider facts you gave and the infrastructure design |
| 7 | `architecture/reference/components/dma-mesh-review-and-simulation-record.md` | What was found wrong and fixed, and what is still open |

A browsable view is on the preview site (`sa-packs.html`, `sa-mesh.html`, `sa-review.html`).

## 3. What the Founder has fixed (do not reopen)

| # | Decision | Source |
|---|---|---|
| 1 | Professional Runtime is the only caller of DMA; the tool loop returns `WAITING_TOOLS`; nine closed tools; no write, send, publish or pay tool | FD-1, ADR-062 |
| 2 | Executors are `ICustomerConnectionInterface` operations in Business Platform, not gateway tools. The gateway stays a library. The stop switch is Business Platform data toggled from the Founder operations area and fails closed | FD-10, FD-11, ADR-063 |
| 3 | The skill's manifest is the catalogue source; Business Platform keeps a copy and chooses prompt layers L1 and L2 | FD-13, ADR-064 |
| 4 | A second inference kind `SKILL_COMPLETION`, disabled until the personal-data scrub step is confirmed | FD-14, ADR-065 |
| 5 | Credit guard over the existing offering-usage chain; top-up is 25% of the monthly hire price with contents derived to hold the 55% floor; late settlements are absorbed by the platform | FD-15, ADR-066 |
| 6 | Policy checks run before the owner sees an item; the Constitutional Engine is final at execution; an unavailable policy service is a system hold the owner cannot approve away | FD-17, ADR-067 |
| 7 | A Contact Book per relationship, row-secured; a stop request survives erasure | FD-20, ADR-068 |
| 8 | **Two owner acts, never merged:** act 1 approves the exact version (the Agent Operation item is the owner's record); act 2 confirms this artifact on this account and time. `PublishAuthority` is a permission, never scope evidence, and a system actor never creates either record | FD-23, REQ-12 |
| 9 | No publishing outside `SandboxAccountIds` until the Founder lifts the limit for a named pilot owner, and not before WC-215 (CE-2) has landed | FD-24 |
| 10 | Graph API: the latest stable version (v27.0 on 2026-12-10), held as a setting with no default in code | FD-25 |
| 11 | Content safety: Azure AI Content Safety in `southindia` as a library in AI Runtime; fail closed | ADR-061 |
| 11a | **One conversation layer for every skill** (Founder, 2026-12-10): the router picks the skill, skills return a structured `OwnerMessage` (never prose), the platform composes it in one voice and her language, and one next step ends every message. Built in the engine contract, first | pack O, REQ-14 |
| 12 | Settings: every new key is a default-off `dma_*` key; UAT and Production stay `{}` until the Founder authorizes values in a pull request | settings policy S1 to S9 |

## 4. Reuse before building (verified in the code on 2026-12-10)

| Need | Existing seam to extend | Do not build |
|---|---|---|
| Agent proposals | `AgentOperationService.ProposeAsync` and the Agent Operation items | A second approval screen |
| Locked artifacts and decisions | `RealWorkArtifactService`, `RealWorkDecisionService` (WC-170) | A new artifact store |
| Credit guard | Billing Engine offering-usage reserve, settle, release, reconcile; WC-170 spend chain; `ConstitutionalToolGateway` already requires a reservation | A new billing path |
| Inference | `GovernedInferenceToolGateway` and the conversation-inference chain (only `PROFESSIONAL_RESPONSE` today) | A second model gateway |
| Owner alerts | `AlertPolicy` / `AlertPolicyService` (quiet hours 23:00 to 06:00 IST, 30 counted alerts a month) | A second alert policy |
| Connections | `ICustomerConnectionInterface`, `ProviderCustodyConnectionInterface`, `SocialConnectionHealthRunner` | A key-returning member on the interface |
| Leads | Contract section 7.5 and `lead_management.py` | A second lead state set |
| Publishing | Publication contract section 8 and the Facebook text publish path | A parallel publish workflow |

## 5. The eight contracts (one pull request each)

| Contract | Objective | Stack | Rows | Buildable? |
|---|---|---|---|---|
| `WC-212` Skill engine | The agent can ask the platform for what it needs, cost is counted, public facts are read honestly, **and every skill routes, speaks and directs the owner through one common conversation layer (pack O)** | Python, Terraform | 112 | Yes, after the ADRs are recorded and the Founder authorizes |
| `WC-213` Owner memory and loop | The platform remembers, tells the owner, lets her approve proposals, learns from results; includes the Graph version move (v27.0 as a setting) and the Business Platform part of the conversation layer | .NET | 68 | Yes; Graph move is date-critical (v21.0 ends 2027-01-21; moved by 2027-01-14) |
| `WC-214` First-release skills | Nine skills that depend on nothing but WC-212 and WC-213: profiling, research, account health, competitor view, presence builder and repair, theme engine, offer advisor, agency operations; each speaks through the conversation layer | DMA image | 134 | Yes, after WC-212 and WC-213 are deployed on Demo |
| `WC-215` Trusted approval for publishing | The engine verifies the owner's real approval; CE-1, CE-2, CE-3 | .NET | 46 | Yes; **CE-2 before `PublishSandboxOnly` is lifted**; the Founder names the engine reviewer |
| `WC-216` Rules and scheduler | Policy checks and slot planning | .NET, Python | 49 | Yes, after WC-215 |
| `WC-217` Publishing hands, Google profile and booking executors, and ten skills | The publish pipeline (Facebook first), two executors and the skills that need a connected channel | .NET, DMA image | 200 | Pipeline yes; executors need Google verification and a merchant account |
| `WC-218` Pictures, Instagram, ads executor and sixteen skills | Safe media with the scanner, Instagram specifics, campaigns and boost inside a cap | Python, Terraform, .NET, DMA image | 291 | After ADR-061, the vendor decision and spend; ads wait for counsel. **Large: club by stack in your plan; you may propose splitting it** |
| `WC-219` Inbox, channel executors, environments and seven skills | The owner's customers' enquiries as one thread with consent, email and replies, UAT and Production readiness | .NET, Terraform, DMA image | 155 | Inbox yes; real channels blocked on Meta review, the WhatsApp partner and counsel |

Total 1,055 requirement rows. Rows marked `blocked` in a ledger wait for a pack, a decision or an outside party. Do not start a blocked row. Skills are released in the order of their readiness (section 5 table of the sequencing decision): nine after WC-214, 19 after WC-217, 35 after WC-218, 42 after WC-219.

## 6. How to work

1. **Authorization.** Present your plan only after the Founder authorizes a contract in the current session. Validate its ledger first (`scripts/validate_requirement_ledger.py`, in the Docker Python runner). The contract may not advance to `IMPLEMENTATION_AUTHORIZED` until that passes.
2. **Analyse first, then plan.** Read the whole contract and every document it names, then write one strategic implementation plan before any code. Combine similar work (same stack, same component, same business outcome) to save time and cost.
3. **Implement all stories first.** Do not run Docker tests after each story. Write the tests alongside the code. Then plan **one complete Docker test pass** after every story is implemented; fix failures by requirement id and re-run only the failing groups, then one final full pass. Commands are in the contract and in section 4 of the start-here page. No host Python, no virtual environment; if a runner is missing, stop and report.
4. **Do not run the pre-checks of commit or PR preparation locally.** Let the real pull request checks run, but follow the pull request rules (template headings, conventional commit subjects that are not sentence case and do not start with a WC number, body lines of 100 characters or fewer, the `Co-authored-by` trailer, the ledger bound to the contract digest). **The Founder merges; you never do.**
5. **Do not watch.** Do not poll or wait on pull request progress or any batch run. Push, report, and stop.
6. **Evidence.** For every requirement record the evidence in the ledger from the final run. The acceptance verdict is `OUT/results.jsonl`, not the green tick.
7. **Switches.** Every new capability is a default-off `dma_*` setting. Never turn one on in UAT or Production. Demo values are set in a pull request that quotes the Founder's authorization.
8. **Header.** Every `src/` file starts with the C-059 header naming the pack section it implements.

## 7. When to stop and raise a blocker

Stop and send a blocker through the Founder to the Chief Solution Architect (pack changes), or the Enterprise Architect (ADR changes), when:

- a pack statement is contradicted by the code or by a provider fact (the packs were written from reading the code; the code can have moved, and you read the Meta documentation more recently than I did);
- a design needs a credential in DMA, or a key, token or vault path in any result, log, prompt, image or row an agent can read;
- a tool beyond the nine, or a write, send, publish or pay tool, seems needed;
- a rupee amount, rate, ceiling or allowance has no basis in the Thread Catalog or the Pricing records;
- a behaviour depends on a legal reading (consent, tax, likeness, reportable material) and no `counsel_status` exists;
- publishing would happen outside `SandboxAccountIds`, or a Demo, UAT or Production change has no Founder authorization;
- you would need to edit `ROADMAP.md`, a Class 1 document or an ADR.

A blocker names the requirement id, what the pack says, what you found, and what you need decided. Do not fix the pack yourself.

## 8. Known weaknesses I want you to test first

| # | Weakness | Where |
|---|---|---|
| 1 | The built Meta connection asks for three Page scopes only, so Instagram is unreachable until the scope-extension step (WC-213) | pack G 1a U1; IT Expert facts G2 |
| 2 | Pack G's delivery URL rule (multi-fetch for the container life) is a hypothesis; Meta states only that the image must be public at the time of the attempt | pack G section 5 |
| 3 | The 72-hour sleeping workflow on Demo is unproven (the dev dynamic config shows a 24-hour cap) | pack K 1a U3; PA P4 |
| 4 | Instagram limits (50 vs 100 posts a day) are inconsistent across Meta's own pages; read the live quota | IT Expert facts G4 |
| 5 | Launch defaults are placeholders: 6 loop steps, 24h and 72h approval windows, 2 Instagram and 1 Facebook posts a day, quiet window 22:00 to 08:00, 60 days of data for a score | decision record |
| 6 | Class names in the packs are working names; keep the behaviour, rename freely with the pack updated through a blocker | packs |
| 7 | ADR-057 (end-customer consent) is still PROPOSED; consent rules are provisional | pack I 1a U5 |

## 9. Owed to you by the Chief Solution Architect

These gaps are mine, not yours. Until each is delivered, the contract that needs it stays design-gated.

| # | Owed | Needed by |
|---|---|---|
| 1 | **Done:** skill packs for all 42 skills, the executors pack, the Enterprise Architect decisions (ADR-069 to ADR-071, record `dma-mesh-ea-batch-3-2026-12-10.md`) and the Business Architect decisions (`dma-mesh-ba-batch-2-2026-12-10.md`), applied to the packs | n/a |
| 2 | **Founder-only or outside, still open:** engage counsel and send the brief (now with CQ-BA-1 to CQ-BA-20 and the executor questions); register the new Thread Catalog units; the Google Cloud project and OAuth verification, and the custody decision before any live Google token; the Razorpay Technology Partner conversation; Temporal Cloud authorization before UAT; the Security Architect's view on fetch-worker authentication | WC-217, WC-218, WC-219 (their blocked rows) |
| 3 | A pack B and L addendum for the context kinds the skill packs need (findings, gap list, approved themes and scripts, locations and clients), a refresh trigger for weekly, monthly and quarterly runs, and a "skill finished" record so one skill can depend on another | before WC-214 is authorized |
| 4 | Thread Catalog unit values (Founder, from the Pricing Console) | before any enable (FA-6) |

The decisions the three skill packs raised are in each pack's "Gaps and open decisions" sections: for the Enterprise Architect (competitor reads, search and analytics sources, a Google connection, how an agency and a multi-location owner are modelled), the Business Architect (score definitions, profile checklist, test thresholds) and the Founder (whether SP and OFR candidates are accepted, fault admission wording with counsel). The house voice is owned by the Business Architect, drafted and translated by DMA's own skills and checked by a second model and a pilot owner (pack O decision 2).

## 10. What blocks production (dated, with owners)

Nothing here turns on Production. These are the items that must exist first; dates are only the ones outside parties or documents fix. "No date" means the Founder has not set one.

| # | Blocker | Owner | Date |
|---|---|---|---|
| 1 | Graph API v21.0 ends; UAT and Production values moved | Founder authorizes, Platform IT Expert (WC-213) | **Move by 2027-01-14; v21.0 ends 2027-01-21** |
| 2 | Website live for the site-based skills | Founder | 2027-01-15 |
| 3 | `PublishSandboxOnly` lift for a named pilot owner | Founder, after WC-215 lands | No date |
| 4 | Meta App Review and Business Verification (`instagram_basic`, `instagram_content_publish`, messaging) | Founder, Meta | No date |
| 5 | Counsel engaged and the brief answered (15 questions drafted) | Founder, counsel | No date |
| 6 | WhatsApp templates approved (nine) and the WhatsApp partner | Founder | No date |
| 7 | Google access: Places key, verified pilot profile older than 60 days, Google review | Founder, Google | No date |
| 8 | Razorpay live keys for payment | Founder | No date |
| 9 | Image vendor choice and its processing-region disclosure | Founder, counsel | No date |
| 10 | Temporal Cloud wiring (absent from Terraform) and ADR-015's stale cost premise | Enterprise Architect, Founder | Before any UAT |
| 11 | UAT and Production declared but not provisioned for the new components; fetch worker, asset store, Content Safety exist in Terraform only after their groups are authorized | Platform IT Expert after Founder authorization | Before any UAT |
| 12 | Production hardening: two replicas, ZRS, NAT gateway, flow logs | Founder | Before any Production start |
| 13 | Margins at candidate prices are 17, 28 and 40 percent against the 55 percent floor; the pilot runs without a price (FD-16) | Founder | No date |

## 11. The handover protocol (so it is safe)

1. The Founder reviews this memo, the contracts and the packs, and says which contract to authorize first.
2. The Platform IT Expert opens a session, reads section 2, validates the ledger, and presents the plan for that contract's first story; the Founder says START.
3. At each story's end the implementer records evidence in the ledger and stops for the next START.
4. Any disagreement with a pack or contract goes through a blocker (section 7), not through an edit.
5. The Chief Solution Architect answers blockers and updates the packs; the Enterprise Architect answers ADR questions; the Founder decides the rest.
6. The Founder merges every pull request.
