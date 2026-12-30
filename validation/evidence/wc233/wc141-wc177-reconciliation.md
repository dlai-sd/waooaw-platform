# WC-233 reconciliation record: WC-141 and WC-177 status against the repository

**Status:** record and proposal. No other Work Contract file is edited by this document. The corrections below are applied, if the Founder accepts them,
by the final WC-233 pull request (work package 6), which the Founder reviews and merges: that is the governance path for a Work Contract status row,
and the derived `SPRINT-REGISTRY.md` and `README.md` surfaces are refreshed by `scripts/run_platform_state_refresh.sh`, never by hand.
Neither Work Contract gains a new implementation obligation from this record.

## 1. WC-177 (database update path and faster application stages)

| Source | What it says |
|---|---|
| `work-contracts/WC-177-deployment-time-and-database-update-path.md` Status row | "GROOMED AND VERIFIED LOCALLY, AWAITING FOUNDER REVIEW. Implementation has not started and needs the Founder's explicit authorization ..." |
| `SPRINT-REGISTRY.md` line 275 | same status; pull requests listed #664, #662, #661, #660 |
| `git log origin/main` | `2c64477b4` docs: add WC-177 (#660); `e263da37e` feat(infra): add the WC-177 database update path and faster deployment stages (merge #661); `6677d4553` workflow step counts (#662); `110d9e69a` restore the keycloak database principal, reuse passed gates (#664); `c82fe7268` order the database update lane fixtures (merge #666) |
| Deployed behaviour (run 52418988844 log) | `wc177-vendor-plan.json` with schema `waooaw.wc177-database-plan/v1`, the file classes `update` and `full`, and the `vendor_reuse` outputs are live in `environment-deployment.yaml` |
| `work-contracts/WC-177-requirements.yaml` | `result: PLANNED` (no row evidence recorded) |

**Discrepancy:** the Status row says implementation has not started, but the implementation was merged by the Founder in #661, #662, #664 and #666 and runs on Demo.
**What is not established:** whether the Founder accepted the implementation against the ledger, and whether each requirement row has evidence. This record does not infer acceptance from a merge.

**Proposed correction (for Founder acceptance):** Status row to read: "IMPLEMENTED ON MAIN (pull requests #661, #662, #664, #666 merged). Founder acceptance and ledger evidence not recorded; the update path
selected `full` on Demo run 52418988844 because five init files fail the update-class guards (WC-233 deployment assessment, section 8)." Ledger result stays `PLANNED` until the owner records row evidence; the five-file
correction and the measured update-path result belong to the separate deployment Work Contract, not to WC-233.

## 2. WC-141 (digest-gated reuse of PR validation on merge)

| Source | What it says |
|---|---|
| Status row | "SCOPED - implementation not started. This PR records scope and decisions only" (PR #609) |
| Scope | `WC141-R001` to `R007`: reuse a passing PR-run gate result on a push to `main` only when the reuse key (gate id, input digest, runner image digest, graph version, workflow digest) matches; only a successful `pull_request` run of this repository no older than 7 days is trusted; every reused gate reported with source run and disposition; `reusable: false` gates, CodeQL, publish and attestation always run; kill switch; fault-injection tests |
| Decision table | "Image retag instead of rebuild: separate Work Contract. It touches attestation and signing" |
| Repository search | No commit implements the reuse resolver; `git log --grep` finds only the scoping commit `4af8ce908` and merge `69b16ebcb`. The related but different tree-keyed image promotion (`scripts/image_promotion.sh`, optional variable) arrived with WC-228 (#767) |

**Reconciliation (no duplicate obligations):**

| WC-233 item | Relationship to WC-141 | Rule |
|---|---|---|
| D3 package (trusted hosted PR evidence reuse on `main`, design and benchmark only) | **Is the subject of WC-141.** WC141-R001 to R007 are the requirements | WC-233 implements the D3 package **by reference to those rows**; it adds no row that restates them. Where the Founder's D3 conditions are stricter (runner identity and attestation, validation configuration, dependencies, execution environment, provenance, merge strategy, concurrent changes, security freshness, nightly full suite) they are recorded in WC-233 section 11.2 as **additions**, and WC-141 is amended by reference when the Founder ratifies the V7 change. Until then the behaviour ships disabled and WC-141 stays SCOPED |
| S06 image digest reuse (carry-forward) | **Is the "separate Work Contract" WC-141 left open** for image retag and carry-forward | No overlap with WC141 rows; it adds the original-build identity and release-admission rules recorded in WC-233 S06 |
| `image_promotion.sh` (WC-228) | Partial tree-keyed predecessor of S05 and S06, optional and off in practice | Superseded by S05 and S06 when they are qualified; retired in WP6 (retirement ledger) |

**Proposed correction (for Founder acceptance):** no Status change to WC-141 now. Add one line to its Record Control: "Reconciled by WC-233 on 30 December 2026: the requirements are implemented through the WC-233 D3
package, disabled until the Founder ratifies the V7 amendment; image carry-forward is WC-233 S06." Status moves only when that package is qualified and the amendment is ratified.

## 3. Evidence and process

| Step | Owner | State |
|---|---|---|
| Record the discrepancies and the proposed rows | WC-233 (this file) | done |
| Founder accepts or amends the proposed rows | Founder | pending, with the review of the WC-233 pull request |
| Apply the row edits, refresh the ledger digests of the two edited contracts, run the platform-state refresh | WC-233 work package 6 | after acceptance |
| Measure the update path and fix the five files | separate deployment Work Contract | not started, not authorised here |
