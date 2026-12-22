# WC-225 Story 0 Record: Institutional Record Reconciliation (Pull Request A)

Owner: Platform IT Expert (Office 10), 2026-12-22. Requirements: WC225-R001 to R010. This record is the single
home of the baseline block (R001), the six-dimension status table (R002) and the roadmap audit (R009). It is
evidence, not authority; it changes no Work Contract text other than the additive Status notes.

## 1. Baseline (R001)

| Field | Value |
|---|---|
| `origin/main` at branch cut | `1529cc8b218eac1c236a10aea833bee726324dd5` (PR #753, WC-225 implementation handover) |
| Branch | `ib/225/pr-a-institutional-record-correction`, cut from that commit; merge base equals it |
| Delivery ledger | `architecture/reference/work-contract-delivery-ledger.yaml`, generated from Git history; newest entry before this change #752 |
| Dirty state at cut | clean; unrelated untracked `test-results/ai-native/` and one architecture PDF stay uncommitted |

## 2. Six-dimension status, WC-212 to WC-224 (R002)

A merge is never a PASS: every row has Implementation at most PARTIAL because no contract's ledger is wholly PASS.
Deployment is `NOT_WITNESSED` unless the contract names a run or read-back; none names a successful Environment
Deployment run id for the Demo, UAT or Production state. Authority cites only words that exist in the repository.
The per-contract evidence is in each contract's own Status note.

| Contract | Authority | Implementation | Merge | Deployment | Verification | Closure |
|---|---|---|---|---|---|---|
| WC-212 | APPROVED (ADR-062..068; WC-208 deviation) | PARTIAL | MERGED (#719, #718) | NOT_WITNESSED | PARTIAL (100/112 rows PASS) | OPEN |
| WC-213 | APPROVED (WC-208 deviation only) | PARTIAL | MERGED (#720, #721) | NOT_WITNESSED | PARTIAL (64/68) | OPEN |
| WC-214 | APPROVED (WC-208 deviation only) | PARTIAL | MERGED (#721, #722, #723) | NOT_WITNESSED | PARTIAL (131/134) | OPEN |
| WC-215 | APPROVED (WC-208 deviation only) | PARTIAL | MERGED (#722) | NOT_WITNESSED | PARTIAL (44/46) | OPEN |
| WC-216 | APPROVED (WC-208 deviation only) | PARTIAL | MERGED (#723) | NOT_WITNESSED | PARTIAL (47/49) | OPEN |
| WC-217 | APPROVED (WC-208 deviation only) | PARTIAL | MERGED (#718, #724, #725) | NOT_WITNESSED | PARTIAL (192/200) | OPEN |
| WC-218 | APPROVED (WC-208 deviation only) | PARTIAL | MERGED (#725, #726) | NOT_WITNESSED | PARTIAL (286/291) | OPEN |
| WC-219 | APPROVED (WC-208 deviation only) | PARTIAL | MERGED (#718, #726) | NOT_WITNESSED | PARTIAL (149/155) | OPEN |
| WC-220 | APPROVED (roadmap deviation; D12 implement) | PARTIAL | MERGED (#727, #729 to #733) | NOT_WITNESSED (#731 records a failed run, 50435194039) | PARTIAL (4/68: R037, R042, R044, R045) | OPEN |
| WC-221 | APPROVED (implementation) | PARTIAL | MERGED (#734) | Demo evidence recorded in the contract; no run id verified here | PARTIAL (11/16) | OPEN |
| WC-222 | APPROVED (build, D1 to D7) | PARTIAL | MERGED (#736) | Demo audit read-back recorded in the contract; model path not live | PARTIAL (5/9) | OPEN |
| WC-223 | APPROVED (model path, durable fix) | PARTIAL | MERGED (#737, #738 by commit titles only; the delivery ledger lists no Work Contract for them) | Demo timing read-back recorded; formal deployment NOT_WITNESSED | PARTIAL (7/13) | OPEN |
| WC-224 | APPROVED for Milestone A only; Milestone B limited to synthetic pages (WC-225 D9); C not authorised | PARTIAL | MERGED (#739 to #743) | NOT_WITNESSED | PARTIAL (26/35 rows PASS) | OPEN |

Decision needed (WC-223): the Founder may attribute #737 and #738 to WC-223 in the delivery ledger. Until then the
ledger stays rule-derived and WC-223 reads "no merged PR recorded" in the generated index.

## 3. Delivery ledger attribution (R005)

The delivery ledger is generated and never edited by hand. Attribution of a pull request to a Work Contract is
derived from Work Contract references in the pull request's commits and branch name; it is evidence of association,
not authority, implementation or completion. The draft's statement that #743 carries no Work Contract is corrected:
the generated ledger lists #743 under WC-224.

## 4. Completion derivation (R006)

`scripts/derive_platform_state.py` treats a Work Contract as complete only when it has merged pull request
evidence and, when a sibling `WC-NNN-requirements.yaml` exists, that ledger has `result` PASS or NOT_APPLICABLE
and no row PLANNED, BLOCKED or without a result. A contract with merged pull requests and an open ledger is
generated as IN PROGRESS. Contracts with no ledger keep the earlier behaviour. The rendering lives in
`scripts/sync_platform_state.py`, which is part of the same single process-control refresh.

## 5. Roadmap audit (R009; `ROADMAP.md` is not edited, escalation E5)

| Statement | Evidence | Proposed correction (Founder decision) |
|---|---|---|
| "Last updated 2026-11-26" (section 1) | Last change to the file 2026-11-26; the repository has since delivered WC-212 to WC-226 work | Update the date with the corrections below |
| Iteration 2, WC-169: "In progress ... built and verified locally" | Registry shows WC-169 IN PROGRESS with #640 to #645 merged; no ledger result recorded here | State the merged pull requests and the open ledger rows |
| Iteration 3, WC-170: "implemented in one pull request ... one Demo deployment after it merges" | Registry lists WC-170 pull requests #640, #643, #645, #717; no deployment run is named | Record merged pull requests and deployment NOT_WITNESSED |
| Iteration 4, WC-171 and Iteration 5, WC-172: "Groomed" | Registry shows both BUILT pending validation, with #645, #647, #648, #651 merged | Replace "Groomed" with the built state and open ledger rows |
| AO-M1, WC-174: "Groomed 2026-11-26 ... build is not authorized" | Pull requests #649, #650, #687, #717, #739 reference WC-174 | Record the later pull requests and the open ledger rows |
| "Size of work" quotation allowing sizable work in a single PR | Founder's own recorded words; WC-225 D3 and the assignment of 2026-12-22 keep one active implementation pull request | No correction; context only |

## 6. Inherited constraints (R010)

The WC-224 sequencing rule (Founder decision D4: the loop proceeds before WC-224 Milestones B and C on synthetic
evidence) and the WC-213 removal-operation boundary appear in the WC-225 contract's decisions, Scope exclusions
and Stop Conditions. `tests/pipeline/test_wc225_inherited_constraints.py` fails if a later edit drops them.

## 7. R007 and R008

README section 5.6 now states that the Founder reviews and merges every pull request and no agent merges its own
work (the before and after text is in the pull request body). The AI-Native Standard already cites ADR-072 as
accepted by the Founder on 2026-12-17 (header, commit `fc92dc4f`); no text edit and no normative change is needed,
so that file's digest is unchanged.
