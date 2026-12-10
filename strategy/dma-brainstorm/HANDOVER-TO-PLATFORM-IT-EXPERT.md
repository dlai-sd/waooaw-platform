# Handover to the Platform IT Expert: the DMA mesh build

**From:** Chief Solution Architect (Office 05, INST-005), Founder session of 10 December 2026
**To:** Platform IT Expert (Office 10, INST-010)
**Status:** documentation only. It authorizes no implementation. Each Work Contract named below needs its own current-session Founder authorization (BOOTSTRAP implementation gate: a Work Contract, an issue or a priority label is not authorization).
**Where the specification lives:** `architecture/reference/components/` (thirteen build packs, the decision record, the start-here page), `architecture/reference/api-specs/` (the tool-loop wire contract), `adr/ADR-061` to `ADR-068`, and `work-contracts/WC-212` to `WC-220`.

---

## 1. Read this first (two minutes)

The Enterprise Architect handed the Digital Marketing Agent (DMA) brainstorm to the Chief Solution Architect. The Chief Solution Architect decomposed it, without redesigning it, into 14 API groups (A to N), 13 build packs with 243 requirements (each with one test and a Docker location), one wire contract and nine Work Contracts, one per slice S0 to S6, with S0 holding the Graph API version move and the Constitutional Engine hardening. You build from those. You do not design.

The rule that holds everywhere: **DMA proposes, the platform executes.** DMA never holds a provider or model credential, never calls out, and returns proposals with empty side effects. Professional Runtime is its only caller. When DMA needs something it says so (`WAITING_TOOLS`) and the platform does it.

## 2. Read in this order

| # | Document | Why |
|---|---|---|
| 1 | This memo | Fixed decisions, contract map, how to work, when to stop |
| 2 | `architecture/reference/components/dma-mesh-implementation-start-here.md` | Gates, build order, Docker commands, settings keys, infrastructure |
| 3 | `architecture/reference/components/dma-mesh-decision-record.md` | FD-1 to FD-25 and the Founder-only actions |
| 4 | The Work Contract you are authorized for, then each pack it names | The pack text is the specification; the contract is the authority to build it |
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
| 9 | No publishing outside `SandboxAccountIds` until the Founder lifts the limit for a named pilot owner, and not before WC-214 (CE-2) has landed | FD-24 |
| 10 | Graph API: the latest stable version (v27.0 on 2026-12-10), held as a setting with no default in code | FD-25 |
| 11 | Content safety: Azure AI Content Safety in `southindia` as a library in AI Runtime; fail closed | ADR-061 |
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

## 5. The nine contracts

| Contract | Slice | Content | Requirements | Buildable? |
|---|---|---|---|---|
| `WC-212` | S0 Spine | Replay fixtures, settings machinery and Thread Catalog rows, tool loop (A), credit guard (M), inference (D), public observation on fixtures (C), context read (B), approval link (F) | 104 | Yes, after ADRs recorded and your authorization |
| `WC-213` | S0 | Graph API version move: `graph_api_version` as a required per-environment setting | 10 | Yes; date-critical (v21.0 ends 2027-01-21; move UAT and Production by 2027-01-14) |
| `WC-214` | S0 | Constitutional Engine hardening CE-1, CE-2, CE-3 and the publish evidence guard | 20 | Yes; **CE-2 before `PublishSandboxOnly` is lifted** |
| `WC-215` | S1 Know and set up | Connection facts (H), owner notifications (N), Instagram scope extension and connected read, registry rows, fetch worker | 32 | Yes, with Founder actions (tester app, Places key, fetch worker spend) |
| `WC-216` | S2 Stay visible | Policy checks (I), scheduler runtime and slot planning (K), asset store and Content Safety, images (E), Instagram publish executor (G) | 91 | Yes, after WC-213 and WC-214 and the Founder's vendor and spend decisions |
| `WC-217` | S3 Be found and trusted | Google profile, reviews, fair review requests | 4 | **No: design-gated.** The packs are owed |
| `WC-218` | S4 Get enquiries | Inbox, contact record, lead case (J); reply, campaign and boost executors; UAT readiness | 21 | Pack J yes; the rest design-gated |
| `WC-219` | S5 Learn and grow | Improvement ledger (L); experiments and reviews; production hardening | 15 | Pack L yes after pilot data; the rest design-gated |
| `WC-220` | S6 Media, print, add-ons | Clips, avatar, voice, print, directories, multi-location, agency add-ons | 3 | **No: design-gated.** The packs are owed |

Total 300 requirement rows. Rows marked `blocked` in a ledger wait for a pack, a decision or an outside party. Do not start a blocked row.

## 6. How to work

1. **Authorization.** Present your plan only after the Founder authorizes a contract in the current session. Validate its ledger first (`scripts/validate_requirement_ledger.py`, in the Docker Python runner). The contract may not advance to `IMPLEMENTATION_AUTHORIZED` until that passes.
2. **Order.** Follow the "Order Of Work" table in the contract. A story may be split, never reordered ahead of what it needs.
3. **Docker only.** No host Python, no virtual environment. Commands are in the contract and in section 4 of the start-here page. If a runner is missing, stop and report.
4. **Evidence.** For every requirement, run the named test at the recorded head and put the evidence in the ledger. The acceptance verdict is `OUT/results.jsonl`, not the green tick.
5. **Switches.** Every new capability is a default-off `dma_*` setting. Never turn one on in UAT or Production. Demo values are set in a pull request that quotes the Founder's authorization.
6. **Commits and PR.** Conventional commit subjects (not sentence case, no WC number first), body lines of 100 characters or fewer, the `Co-authored-by` trailer. Before the final commit run `sh scripts/run_platform_state_refresh.sh`; then `scripts/prepare_pr_body.sh` (with `bash`, a body file inside the repository, `--expected-worktree "$PWD"` and `--expected-head "$(git rev-parse HEAD)"`). **The Founder merges; you never do.**
7. **Header.** Every `src/` file starts with the C-059 header naming the pack section it implements.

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
| 1 | The built Meta connection asks for three Page scopes only, so Instagram is unreachable until the scope-extension step (WC-215) | pack G 1a U1; IT Expert facts G2 |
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
| 1 | The per-skill conversion list for the skills first served in S1 (1b, P9, P10, BR) and S2 (TH, 2, 4, 5, SB, 9): which tools each uses and which step functions it needs | before WC-215 is authorized |
| 2 | The Google Business Profile executor pack and the reply executor pack | WC-217, WC-218 |
| 3 | The boost and campaign pack (after the counsel brief and the Founder's reading of the EA memo) | WC-218 |
| 4 | The experiments and quarterly review pack | WC-219 |
| 5 | Packs for clips, avatar, voice, print, directories, multi-location and agency add-ons | WC-220 |
| 6 | Thread Catalog unit values (Founder, from the Pricing Console) | before any enable (FA-6) |

## 10. What blocks production (dated, with owners)

Nothing here turns on Production. These are the items that must exist first; dates are only the ones outside parties or documents fix. "No date" means the Founder has not set one.

| # | Blocker | Owner | Date |
|---|---|---|---|
| 1 | Graph API v21.0 ends; UAT and Production values moved | Founder authorizes, Platform IT Expert (WC-213) | **Move by 2027-01-14; v21.0 ends 2027-01-21** |
| 2 | Website live for the site-based skills | Founder | 2027-01-15 |
| 3 | `PublishSandboxOnly` lift for a named pilot owner | Founder, after WC-214 lands | No date |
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
