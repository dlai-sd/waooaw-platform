# PROJECT_STATE.md
**State Schema:** 2.0.0
**State Revision:** 384
**Last Updated:** 2026-12-11 (repository state through PR #725 merged as 3f14777328; checkpoint text below is hand-maintained)
**Purpose:** Current operational snapshot for bootstrap, recovery, and automated sprint controls; keep it below 200 lines, update checkpoints in place, and retain durable detail in the owning Work Contract, Goal, review, evidence artifact, Git history, or archive index.
---
## Institutional Snapshot

Counts, versions, dates and the latest delivered Work Contract are not typed here: they are derived by
`scripts/derive_platform_state.py` and rendered into `README.md` Platform Status, `SPRINT-REGISTRY.md`
(Work Contract index), `constitution/AGENT-ENTRY.md`, `ARCHITECTURE.md` and the Last Updated line above.
`scripts/run_platform_state_refresh.sh` refreshes them in Docker before every PR, and
`scripts/prepare_pr_body.py` plus the `quality:platform-state` gate fail when they are stale.

ROADMAP: `ROADMAP.md` is the only roadmap and progress record (Founder decision 2026-11-24, FR-006). Strategy:
platform-led, DMA-proved. Current iteration: Iteration 1 (WC-168), implementation in progress. Deviation needs the Founder's written approval.

RECONCILIATION (state revision 384, 2026-11-23): Revision 383 and its checkpoint narrative (WC-060 through
WC-136) are retained verbatim at git object `edd9f9e4:constitution/PROJECT_STATE.md` and indexed in
`PROJECT_STATE_ARCHIVE.md`. Pull requests #603 through #620 merged between 2026-11-20 and 2026-11-23 and
supersede revision 383's statements that WC-136 to WC-147 awaited Founder review or merge.

CURRENT POSITION: Gate G5 CLEAR, Implementation phase, autonomous halt false. Latest delivered Work Contracts on
`main` (merged PR evidence in the ledger): WC-136 Workbench, Spend Accounts and Pricing Engine (#604, every flag
default-off); WC-137 platform access and per-environment settings (#605); WC-138/139 CI speed-up and policy
enforcement (#606, #607); WC-140/142/143/145/146 Demo deployment-time reduction (#608, #610 to #613); WC-144
Founder pricing screen repairs (#614); WC-147 cloud workload credential issuance (#615, #616); WC-148 Founder
provider and credential screen (#617); WC-149 paid provider consumption (#618); WC-150 private listener start-up
guard (#619); WC-151 WID leaf issuer root-key defect (#620). WC-141 digest-gated validation reuse is scoped only.

IN PROGRESS (2026-11-28): WC-176 chunks A to C (customer journeys: route markers, Alerts, Settings, data requests,
runtime bindings, plain readiness, Trial end, Hire hand-off, captured-payment safety, renewals, GST invoice view,
runbooks) are implemented on branch `ib/176/customer-journeys-abc` in one pull request on Founder direction
(Release Qualification ON for this PR; Docker validation once at the end). WC-177 (#661, #662) is merged. Open:
R009 first Trial reply is partly built (bounded adapter reply, needs a live check and the DMA 1.2.0 conversation
operation for configured agents); Founder steps remain: publish the package and activate it on the Pricing page
(runbook `dma-starter-package-demo.md`); Founder decision D6 (data kept after a Trial) is conservative at 90 days
and configurable; D3 data erasure is a recorded request, not an automatic erasure. No Demo run of WC-176 has
happened; Skill 24 live proof follows a Founder-started deployment.

DMA mesh work contracts (2026-12-10 and 2026-12-11), each Founder-authorized for its own session, one pull request each, every switch
default off and nothing deployed. Detail lives in each contract's requirement ledger (`work-contracts/WC-NNN-requirements.yaml`).

| Contract | State | Ledger and what is open |
|---|---|---|
| WC-212 Skill engine | Merged (#719) | Fetch worker deployment (R111, Founder spend and security decision), Places key and unit values (Founder), live wiring of the signed calls |
| WC-213 Owner memory and loop | Merged (#720) | Graph version required (demo v27.0, UAT and Production v21.0, policy row S10); owner language source, model router |
| WC-214 First-release skills | Merged (#721) | 131 of 134 PASS; R134 BLOCKED (Demo run); R012, R013 partial; two pilot owners unnamed, skill 1b needs owner access grants |
| WC-215 Trusted approval for publishing | Merged (#722) | 44 of 46 PASS; R023 (Demo replay), R039 (executor half, WC-217); `PublishSandboxOnly` not lifted |
| WC-216 Rules and scheduler | Merged (#723) | 47 of 49 PASS; R031 (72-hour sleep, Demo only) BLOCKED; R049 (Demo qualification) PLANNED; both shown on the public working paper `strategy/dma-brainstorm/delivery-path.html` section 7 |
| WC-217 Publishing hands | Merged (#724) | 192 of 200 PASS; R025 (engine half), R042, R140 PLANNED; R156, R171, R184, R197, R200 BLOCKED on Founder gates and Demo |
| WC-218 Pictures, Instagram, ads, sixteen skills | Merged (#725) | 286 of 291 PASS; R230 PLANNED (website executor); R251, R265, R287, R291 BLOCKED (no audience executor, live boost, counsel, Demo) |
| WC-219 Inbox, channels, environments, seven skills | In review (branch `ib/219/inbox-channels-environments-and-skills`) | 149 of 155 PASS; R051, R052 PLANNED (UAT Temporal and Production hardening are Terraform code only; Founder decisions open); R067 PLANNED (skill 7 does not yet call the P5 review-ask builder); R137, R152 BLOCKED (no email provider, unit or feedback route); R155 BLOCKED (Demo run). Founder additions (outside the contract index, tests listed in the PR): Founder runtime switches (policy row S11), one-tap confirm of a paid booking hold, closed wallet, website-hosting and image-vendor models, and the WC-218 wiring |

| Founder decision (2026-12-11) | Recorded |
|---|---|
| Constitutional Engine reviewer | Yogesh Khandge (Founder); the merge of PR #722 is his review |
| `CSAM_DETECTED` evidence list | Confirmed as built: a verdict id, the scanner rule-set version and digests of the prompt and the asset, never the content |
| R127 gap | Fixed in WC-216: owner or delegate role checked on the approval paths; two active delegates give neither standing |
| Skill 18 agency model | Each client keeps its own owner; the agency is that client's one named delegate |
| Open after WC-217 (fixed in WC-218, no Founder input) | A scheduled run's context is fetched from the platform on demand; the fail-closed helpers (Google owner approvals, booking terms, payment readiness, booking notice queue, owner notices) have real implementations that still refuse when their source or switch is absent |
| A payment never auto-confirms a booking | Founder chose option B on 2026-12-11: a paid hold gets a one-tap confirm in the owner digest (built in WC-219: the owner's existing second act, amount, currency, payee, slot and expiry re-checked at the tap); a payment alone never confirms. The auto-confirm question to the Enterprise Architect (`dma-mesh-it-expert-ea-request-auto-confirm-2026-12-11.md`) stays open |
| Founder switches screen | Founder chose "turn each on or off at runtime" (2026-12-11): `/founder/switches`, step-up needed, policy row S11; sandbox lifts, wallet authority, kill switches and Production spend switches stay locked; vendor secrets go only through Admin > Providers |
| Models (wallet, website hosting, image vendor) | Built as closed lists that start at UNDECIDED or NONE and refuse before any spend; recommended choices shown on the screen (PREPAID_BOOST_WALLET, WAOOAW_HOSTED_STATIC, GEMINI_IMAGE); the Founder picks and enters the vendor key |

Founder gates still open across the mesh work: Google custody keep-or-exit, the booking merchant account and Razorpay live keys, Meta App
Review, Google verification, a named pilot owner, the image vendor choice and asset spend, counsel before any campaign, boost or customer
message, the email provider, and a Founder-authorized Demo deployment for the Demo-only rows. Open engineering item: the workload-identity
grant secret is within a few bytes of its 4 KiB headroom rule (`tests/constitutional/test_wid_issuer.py`), so the next internal route grant
needs a more compact grant format first; the five inbox routes and the Professional Runtime contact gateway wait for it.

Working pattern from WC-220 onward (Founder suggestion, 2026-12-11): start a new session per contract. A fresh session reads
`architecture/reference/ENGINEERING-MAP.md`, this file, and `architecture/reference/implementation-working-patterns.md` (the pull request
rules, Docker commands, gate scripts, slips to avoid and the package brief template), then the one contract; sub-agents are used only when
the Founder agrees to the cost.

OPEN, NOT CLOSED BY MERGES: WC-134 full completion still needs separately authorized protected Meta readback,
exact-candidate activation and spend, working alert receipt and own-number/public-sender live cohorts; WhatsApp
traffic stays governed by its own activation records. WC-136 open notes (Keycloak step-up setting, C3-02 free-tier
finding, deferred top-up purchase, RUN_NOW and CHANGE_APPROVAL_MODE) are recorded in its Implementation Record.
No Demo, live-provider or real-phone acceptance is claimed by this file. Work Contract files still carry the
status text written at authoring time, so merged records may read "IN PROGRESS"; the generated index lists the
merged PRs that reference each one.

## Authorization Boundary

GOAL-006 Phase 3 execution is authorized only inside FA-052: the named Azure tenant/subscription,
Central India, INR 15,000 one-time and INR 10,000 monthly ceilings, Demo/UAT and dark Production
boundaries, independent evidence gates and validity period. FA-052 does not authorize customer
traffic, material Production risk acceptance, Platform Operations activation, final Goal acceptance,
PR approval or merge. A failed constitutional, security, evidence, recovery, scope or cost gate stops
progression.

## Current Blockers

P3-EX11 offline readiness remains blocked until INST-009 accepts the Production edge, data, runtime,
recovery, cost and shared-state ownership inputs. Provider-backed planning also requires protected
Production GitHub environments and exact current-session Founder authority.
C-001 emergency-halt integration blocks Production apply and activation, which remain prohibited.
CB-011 (`blockers/CB-011-wc109-product-qualification-gaps-2026-09-30.md`) remains OPEN and blocks release of
the products governed by AS-001, AS-003 and AS-005 until later agent product Work Contracts provide direct
passing evidence; the Founder-approved WC-109 disposition retains each as terminal `BLOCKED` with exact
`BLOCKED-DEFERRED` evidence and does not close CB-011 or authorize product readiness.
CB-009 (WC-085 tenant provisioning) records the contract gap resolved for the existing-stack path with
delivery qualification outstanding. CB-021 (ADR-046 cloud workload credentials) states design approved and
implementation in the IB-147 pull requests (#615, #616, merged); confirm and record its closure.
Item-level blockers older than 2026-10 are historical: read `blockers/` and the archived revision 383 only on demand.

## Next Authorized Action

No implementation Work Contract is selected by this file. Select the next item with the Founder from the open
items above and the generated Work Contract index. Do not infer deployment, provider activation, Azure, UAT,
Production, customer-traffic, approval or merge authority from repository qualification.

Obtain INST-009 acceptance of the Production edge, data, runtime, recovery, cost and shared-state
ownership inputs required for P3-EX11 offline readiness. Do not activate the Production runner, run
a Production plan/apply, change DNS, or accept customer traffic without separate Founder authority.

## History And Evidence

- WC-137 / IB-138 (platform access, per-environment feature settings, WhatsApp consent-first flow):
  `work-contracts/WC-137-platform-access-and-environment-feature-settings.md`; standing rules in
  `standards/PLATFORM-SETTINGS-AND-ACCESS-POLICY.md`.
- Revision 383 checkpoint narrative (2026-08-12 through 2026-11-20): git object
  `edd9f9e4:constitution/PROJECT_STATE.md`.
- History through 2026-07-22: `constitution/PROJECT_STATE_ARCHIVE.md`.
- History from 2026-07-23 through WC-059 closure: git object
  `b0dbe9c^2:constitution/PROJECT_STATE.md` (the merged PR #265 head snapshot).
- Schema-v2 governance record and independent review:
  `work-contracts/WC-061-project-state-v2-governance.md` and R-085.
- GOAL-006 Phase 2 delivery: PR #284 merged as `f52811436c900c2405aad871c43c88c073ae55fb`;
  post-merge closure PR #285 merged as `b0f1385a07ae02be1cbfd8b9b65f55acd498c65c`; WC-072
  and R-120 through R-126 are the durable evidence.
- GOAL-006 Phase 3 readiness: WC-073 and R-127 merged through PR #286 as
  `94701362d957fdc13d88bc7637c8b773a7cfb385`; WC-074 adds a planning-only enterprise delivery delta.
- GOAL-006 enterprise delivery addendum: WC-074 and R-128 merged through PR #287 as
  `bb511099ca5ff693ea538223e3779e4887421a99`; FA-050 stopped and FA-051 completed P3-WC01 read-only evidence.
- GOAL-006 cloud-only repository delivery: R-131 approved frozen SHA `199336c9`; PR #289 was merged
  by the Founder to `main` as `d49dad13fa3d7e9a670d847010f7b73e5612da51`. Post-merge execution
  backlog P3-EX01 through P3-EX11 is recorded in the P3-WC01 readiness evidence.
- Founder Commercial Governance formalization: PR #275 merged by the Founder to `main` as
  `2276ab2` on 2026-08-12; WC-064 remains ready for owner routing.
- Earlier completed work remains authoritative in its owning Work Contract, Goal, review,
  constitutional record, and repository history; it must not be copied back into this file.

---

## SPRINT_STATE_MACHINE
<!-- Machine-readable by autonomous-sprint.yaml. YAML-parseable block. -->
<!-- Edit ONLY the fields below. Do not alter the heading or fenced-block structure. -->
<!-- Task progress lives in work-contracts/WC-NNN-*.md, not here. -->

```yaml
autonomous_halt: false
platform_phase: IMPLEMENTATION
current_sprint: WC-034
sprint_status: DONE
branch: ib/014/wc034-f3-implementation
consecutive_failures: 0
tasks_done:
  - WC034-08
  - WC034-09
  - WC034-10
  - WC034-11
  - WC034-12
tasks_remaining: []
notes: |
  WC-034 F3 is complete and PR #254 merged as 8a1fcfa.
  This control block is retained for pipeline compatibility; it grants no new authority.
```

## Platform Delivery Summary

Last PM report: 2026-08-25
Platform Status issue: see GitHub Issues with label `platform-status`
