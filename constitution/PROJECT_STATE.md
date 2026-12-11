# PROJECT_STATE.md
**State Schema:** 2.0.0
**State Revision:** 384
**Last Updated:** 2026-12-11 (repository state through PR #723 merged as febc8ea077; checkpoint text below is hand-maintained)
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

DELIVERED (2026-12-10): WC-212 Skill engine merged (PR #719, 24fc1f81): tool loop, credit guard, governed inference kinds with the
personal-data scrub, conversation layer, observation sources, the safe-fetch worker code, the prompt layer registry, the Founder
kill switch and the engineering map. Every new setting and both inference kinds default off; Thread Catalog units stay
`PENDING_FOUNDER_AUTH` at value 0. Still open from it (ledger `note` fields): the fetch worker deployment (R111, blocked on the
Founder's spend and the authentication decision), the BP owner hook for the two new kinds, the Places key and unit values
(Founder), and the live wiring of the signed PR to BP and AIR calls. No Demo run has happened.

DELIVERED (2026-12-10): WC-213 Owner memory and loop merged (PR #720, b25ae852): required Graph version setting (demo v27.0, UAT and
Production explicit v21.0, recorded as policy row S10), connection facts and events, context read with provenance, the improvement
ledger, the owner digest and alerts, routing for several pinned skills and the approval core. Every switch defaults off. Still open
(ledger `note` fields): the live wiring between Professional Runtime and Business Platform, the owner language source, the model
router, and the link from item approval to the WC-170 artifact.

DELIVERED (2026-12-10): WC-214 First-release skills merged (PR #721, b5adc1c9): the nine skills of the first release in the digital
marketing image (profiling, market research, account health, competitive intelligence, presence builder and repair, campaign theme,
offer and pricing, agency operations). Nothing is switched on.

| Area | Result |
|---|---|
| Ledger | 134 rows: 128 PASS, 4 BLOCKED, 2 PLANNED at merge. After WC-215 (2026-12-11): 130 PASS, 1 BLOCKED (R134), 3 PLANNED (R012, R013, R127). After WC-216 (this PR): 131 PASS, 1 BLOCKED (R134), 2 PLANNED (R012, R013) |
| BLOCKED rows | R126 to R128 (.NET row-security tests, which depended on the undecided agency model): the Founder decided on 2026-12-11; WC-215 built them (R126 and R128 PASS) and WC-216 closed R127 with the role check. R134 (the Demo run needs WC-212 to WC-216 deployed on Demo) stays BLOCKED until the Founder authorizes a Demo deployment |
| PLANNED rows | R012 and R013, only partly covered, with notes |
| Founder approvals | Recorded in the PR: Graph version values, new policy row S10, R010, R008, R065 |
| Gates still open | Two pilot owners not named; skill 1b needs owner access grants. The skill 18 agency-owner model is decided (2026-12-11): each client keeps its own owner, and the agency is that client's one named delegate |

DELIVERED (2026-12-11): WC-215 Trusted approval for publishing merged (PR #722, c93bea82): Constitutional Engine hardening (CE-1, CE-2,
CE-3), the artifact, evidence and scope acts of the approval, and the publish evidence guard, plus the WC-214 row-security tests R126
to R128. All three switches default off and `PublishSandboxOnly` is not lifted. Ledger: 46 rows, 44 PASS, 2 PLANNED (R023 needs the
Demo acceptance replay; R039 executor half belongs to WC-217).

| Founder decision (2026-12-11) | Recorded |
|---|---|
| Constitutional Engine reviewer | Yogesh Khandge (Founder), named by the Founder in the session of 2026-12-11; the merge of PR #722 is his review |
| `CSAM_DETECTED` evidence list (assumption A2) | Confirmed as built: only a verdict id, the scanner rule-set version, and digests of the prompt and the asset (never the content); stricter than the spec |
| R127 gap (item approval paths check membership, not role; the one-delegate rule is not enforced) | Fixed inside WC-216 (Founder: "Fix it inside WC-216"): owner or delegate role is checked on the approval and scope paths whatever the guard switch, and two active delegates give neither standing |

DELIVERED (2026-12-11): WC-216 Rules and scheduler merged (PR #723, febc8ea0): the eleven policy checks and the policy service (pack I),
the scheduler runtime, slot planning and publish-due (pack K), and the R127 role-check and one-delegate fix (WC-214 R127 is PASS). Every
switch defaults off. Ledger: 49 rows, 47 PASS, 2 open:

| Open row | State | Why |
|---|---|---|
| R031, the 72-hour sleeping workflow | BLOCKED | Provable only on Demo after a Founder-started deployment; the workflow shape is tested in Docker |
| R049, the rules-and-scheduler exit | PLANNED | Both Docker exit replays pass; the Demo qualification run with synthetic customers was not done |

Both rows are also shown on the public working paper `strategy/dma-brainstorm/delivery-path.html` (section 7). The three scheduler pieces
WC-216 left unwired (stop barrier, item-facts read, owner-notice declarer) are wired in WC-217, story 1, because the publish pipeline needs
them; until then a dispatch fails closed and reports a slip rather than publishing.

IN REVIEW (2026-12-11): WC-217 Publishing hands (Founder-authorized for this session only), pull request from branch
`ib/217/publishing-hands-and-skills`: the publish pipeline (pack G), the Google profile and the booking and payment executors (against
fakes), the scheduler wiring, and ten skills (21, 9, P1, 20, P4, 19, 2, 6, P8, AVL). Every switch defaults off; no live Google token,
payment or publish. Ledger: 200 rows, 192 PASS, 3 PLANNED (R025 the Constitutional Engine half, R042 the digest-only trace table and
purge, R140 the multi-location row-security test) and 5 BLOCKED (R156, R171, R184, R197 on Founder gates and later contracts, R200
the Demo wave exit). Founder gates still open for this contract: Google custody keep-or-exit, the booking merchant account and
Razorpay live keys, Meta App Review, Google verification, and a named pilot owner. The scheduler's stop barrier, item-facts read and
owner-notice declarer are wired; the run context of a scheduled run is kept in memory only.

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
