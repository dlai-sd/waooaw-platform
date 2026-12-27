# WC-229 final author review (revision 3, preparation closure)

> **SUPERSEDED by `wc229-final-author-review.md` (revision 4).** This review concluded "Met" on all 17 points and no contradiction; the independent review IR3 found blockers it missed. Kept as history only.

Reviewer: the Platform IT Expert as author; **not independent**. Reviewed: the integrated contract and ledger, specification Part III, WC-230 and WC-231, the registers, the reports, the instruments and the ADR texts. This is preparation verification, not runtime qualification.

## 1. The 17 verification points
| # | Point | Result | Evidence |
|---|---|---|---|
| 1 | Complete professional target coverage | Met | Spec III.1 to III.4: PI-01 to PI-12, 13 responsibility groups with target, today, dependency and gate; no target removed for being unavailable |
| 2 | 23 competencies and 20 business profiles accounted for | Met | `competency-register.csv` (23); spec III.3 appendices B01 to B20; launch table in the model; P6.3 depth |
| 3 | Every historical skill has a governed disposition | Met | `skill-disposition-register.csv` (41 rows, 5 dispositions) |
| 4 | Expertise-authoring requirements complete | Met | III.3 deliverables, ownership, quality, versioning, retrieval, composition, review, qualification; `cba-expertise-authoring-register.csv`; EX-1 to EX-10 |
| 5 | Commercial, taxation and employment complete | Met | CM-01 to CM-30; read-back report; assumptions register; WC-230 |
| 6 | Six-core ownership and reuse | Met | `six-core-integration-register.csv` (CE, BP, PR, AIR, WBE, Web, DMA assets); no parallel mechanism; none found infeasible |
| 7 | Institutional and constitutional conformance | Met with open items | `ca-conformance-register.csv` carried; D2 and D4 corrected through WC-230; lesson storage through WC-231; open items are gates, not defects |
| 8 | All 44 Founder dispositions accurately incorporated | Met | `founder-decision-record.csv` verbatim; integration report with kind, location and open items; instruments not issued |
| 9 | All 195 historical mappings reconciled | Met | crosswalk generator `--check` current; independent regex scan found none missing |
| 10 | Story and requirement accountability | Met | workstream map 54 rows (46 stories, 8 rules) each assigned once |
| 11 | No missing acceptance or completion-evidence binding | Met | 67 story bindings: 62 adequate (positive and failure case, fixture, mechanism, evidence), 5 with defined completion evidence |
| 12 | Correct ledger digest | Met | WC-229 `f52edb99…`, WC-230 `bd60ca3c…`, WC-231 `b40ae43b…`; validator passed for all three; simulation confirms the match |
| 13 | Consistent migrations, dependencies, rollback | Met | WC-230 and WC-231 migration and rollback sections; gate register; plan section 4; rollback never deletes evidence or billing events |
| 14 | Complete qualification and release gates | Met | spec III.10; gate register G-18, G-26, G-27 and the activation gates |
| 15 | No unauthorised expenditure, implementation or activation | Met | none incurred or performed; read-only investigations only; no counsel or reviewer engaged; no price registered |
| 16 | Execution methodology incorporated | Met | contract section "Implementation execution", WC229-R054, plan sections 8 to 11 |
| 17 | No material contradiction between controlling documents and supporting registers | Met after corrections | see section 2 |

## 2. Defects found and corrected
1. **Generator truncation.** The `wc229_csa_register.py` edit session left the file truncated; I restored it from git and re-applied the changes, moving the new logic into `wc229_acceptance_extension.py`. Regenerated registers verified with `--check`.
2. **Thirteen corrective stories lacked a positive or a failure case** after the first binding run; 15 further acceptance cases added.
3. **Delegated reallocation stated as 20 percent** in the CSA design, state specification and test CT-P02; corrected to 25 percent (20 percent is the reserve).
4. **Stale Founder-decision identifiers** (FD-n) in the contract story table, expenditure and gates; replaced by WD identifiers; the historical FD table is kept as labelled history.
5. **Superseded text presented as current:** banners added to specification T14, T15, T16, T17 and T20, to the CSA, EA and Constitutional Analyst responses and to the EA ADR proposal; CBA revision 3 already marks its superseded top-up and wording.
6. **Simulation script** failed on the new dependency notation and requirement count; updated (parenthetical notes ignored, WD and corrective-contract dependencies accepted, 54 requirements).
7. **Roadmap row** first copied the WC-228 sentence that iterations are unchanged; removed because the Founder did not state it.
8. **Read-back finding on Starter** (thin margin) was not in the model; a `readBack` sensitivity block and the assumptions register were added; quantities left unchanged and provisional.
9. **Process deviation:** I used `sed -i` and a shell append on generator scripts during integration, outside the file-edit rule; results were re-linted and re-checked.

## 3. Findings stated honestly
- Starter is thin under catalogue-marked-up infrastructure, trial observation-read cost and a 3 percent payment fee (59.39 percent): the first quantity to re-size after measurement.
- The allowance-grant path and per-activity ceiling enforcement do not exist and are new engineering.
- Two PIE refinements are unconfirmed by the CSA.
- Only 27 gates are listed; additional gates may appear at EM-1 inspection.

## 4. Limits
Mechanism paths are to be authored; no Docker implementation test exists or was run; deployed environments were not read; the independent reviewer has not seen the package; counsel and Founder-instrument inputs are open.

Preparation only: no implementation, expenditure, deployment, publication, pricing change, admission or activation is authorised.
