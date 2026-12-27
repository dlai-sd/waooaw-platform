# WC-229 Founder decision package: author review

Reviewer: the Platform IT Expert as author; not independent. Reviewed: `wc229-founder-decision-package.md`, `registers/founder-decision-register.csv`, `registers/founder-decision-crosswalk.csv`, `wc229-proposed-founder-instruments-consolidated.md`, `wc229-final-integration-plan.md`, `scripts/professional_evaluation/wc229_founder_package.py`.

## Checks run (Docker `waooaw-platform-test-runner-python:local`)
| Check | Result |
|---|---|
| `wc229_founder_package --write`, then `--check` | current: 44 decisions, 195 crosswalk rows, no duplicates |
| Every canonical decision has at least one historical identifier; no empty register field; no duplicate canonical title | passed (the first run found six decisions with no historical identifier, WD-02, 09, 16, 30, 40, 41; each now carries the Constitutional Analyst, CSA or ledger identifier it arose from) |
| Every FD, FR, FR-A to FR-E, CFD, CFR, GA and U identifier found in the committed WC-229 artifacts is in the crosswalk | passed (independent regex scan, zero missing) |
| Required identifiers FD-1 to FD-19, FR-1 to FR-8, FR-A to FR-E, CFD-1 to CFD-8, CFR-1 to CFR-9 present | passed |
| Namespace collisions FD-20 and FD-21 (CBA revision 2 against ADR-068) | separated as FD-20@CBA, FD-21@CBA, FD-20@ADR-068, FD-21@ADR-068 |
| `ruff check`, `ruff format`, `mypy --strict` on the generator | clean |

## Completeness against the assignment
| Assignment item | Where |
|---|---|
| One canonical identifier per distinct decision; historical mapping including superseded, duplicate, already decided, withdrawn | register and crosswalk (status counts: 37 primary, 58 duplicate, 7 split, 3 already decided, 1 superseded, 1 renamed, 1 rejected by later determination, 2 determined, 85 institutional answers) |
| Nine decision-ready elements per decision | generated blocks (decision, recommendation, evidence, alternatives, dependencies, instrument, proposed response, timing, merged identifiers) |
| Grouping: constitutional rights, commercial, architecture, professional intelligence, engineering, qualification, activation | groups 1 to 7 |
| Approve now separated from gates | "Decisions by timing": 24 NOW, 5 NOW_PLACEHOLDER, 3 AFTER_READBACK, 2 AFTER_COUNSEL, 3 WORK_CONTRACT_GATE, 7 GATE |
| Every listed integration consideration (39 items) accounted for | package section 4 |
| Governance instruments consolidated with placeholders | instruments file I-1 to I-12, none issued |
| Integration plan: changing artifacts, determined corrections, blocking decisions, increment dependencies, later gates | integration plan sections 1 to 5 |

## Consistency
- Latest determinations supersede earlier proposals in the order Constitutional Analyst, CBA revision 3, CSA, EA, revision 2; the supersession table (package section 2) lists thirteen changes.
- The Constitutional Analyst's CFR-2 (weekly tranches) is replaced by exposure-based pacing as the Founder directed; this is stated, not hidden.
- Established Founder decisions are not reopened: fee range, 60 percent (recording and definition only), optimise across skills, no assumed ads, D6, D7, ADR-068 retention.
- 19 integration-blocking decisions are listed identically in the package and the integration plan.

## Defects found and corrected before commit
1. First run showed six decisions with no historical identifier; each is now linked to its origin.
2. Group ordering listed Qualification before Engineering; generation now sorts the groups.
3. The first draft of the package had no section heading before the generated region; added.
4. mypy flagged a reused loop variable of two types in the generator; renamed.

## Residual limits
1. The two PIE refinements (goal revision in the pairing key; uncertain exposure after expiry) are my proposals; the CSA has not confirmed them.
2. The early-use ceiling, refund period, claim period, markup treatment, alert threshold and top-up limit are placeholders or provisional recommendations.
3. Crosswalk rows for institutional answers (EA, CSA, CBA decision identifiers and findings without a Founder dependency) are mapped "not a decision" by rule, not individually argued.
4. No Founder decision is simulated; no instrument is issued; the contract, ledger digest, ADRs, Constitution, Procurement Ledger and prices are unchanged.

Preparation only: no implementation, expenditure, deployment, publication, pricing change, admission or activation is authorised.

## Addendum: execution methodology update
Added integration plan sections 8 to 11 and `registers/implementation-workstream-map.csv` (generator `wc229_workstream_map.py`). Checks (Docker): `--write` then `--check` current, 53 rows (46 stories and 7 rules) each assigned once; `ruff` and `mypy --strict` clean; the decision generator `--check` still current. Defect found and corrected: the first count of stories without bound acceptance specifications included P2.4 as an implementation story; it is a Founder decision story and is now grouped with the read-only stories (21 stories without a bound specification, 16 needing binding at integration). Limits: workstream assignments are a PIE proposal for the strategic plan, confirmed or changed by the inspection in EM-1; no implementation was started and no institutional decision reopened.
